"""
委外上传批次 Service：Excel 解析、双库 enrichment、本地 CRUD、发起询价
"""
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustUploadBatch, EntrustUploadLine, EntrustOutsourceRequest,
    EntrustProject, EntrustMold, EntrustPart,
)
from module_entrust.entity.vo.entrust_vo import InquiryCreate
from module_entrust.service.drawing_service import normalize_mold_code, lookup_drawings, ensure_project_drawings
from module_entrust.service.external_cost_service import ExternalCostService
# ExternalOutsourceService: outsource list verification removed
from module_entrust.service.inquiry_service import InquiryService
from module_entrust.service.process_service import ProcessService
from module_entrust.utils.excel_upload_parser import parse_outsource_excel, resolve_outsource_type
from module_entrust.utils.spec_lwt import format_spec_lwt

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 模块级后台拆图函数（与 project_controller 中 _run_background_in_thread 同模式）
# ---------------------------------------------------------------------------
import asyncio as _asyncio


def _resolve_drawing_status(success: int, failed: int) -> str:
    """根据拆图成功/失败数量确定项目图纸状态。"""
    total = success + failed
    if total == 0:
        return 'none'
    if failed == 0:
        return 'done'
    if success == 0:
        return 'error'
    return 'partial'


async def _do_background_split(batch_id: int, project_id: int):
    """独立事件循环中执行：查找/拆图，更新 drawing_status"""
    from config.database import create_async_db_engine, create_async_session_local
    from module_entrust.utils.background_async import (
        is_transient_db_error,
        sync_update_project_drawing_status,
    )

    max_retries = 3
    last_err: Exception | None = None

    for attempt in range(max_retries):
        engine = create_async_db_engine(echo=False)
        session_local = create_async_session_local(engine)
        try:
            async with session_local() as db:
                from module_entrust.entity.do.entrust_do import EntrustProject

                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == project_id)
                )).scalar_one_or_none()
                if proj and proj.drawing_status != 'splitting':
                    proj.drawing_status = 'splitting'
                    await db.commit()

                result = await UploadService.ensure_drawings_for_batch(db, batch_id)
                logger.info(
                    f'[后台拆图] batch={batch_id} 完成: 成功 {result["success"]}，失败 {result["failed"]}'
                )

                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == project_id)
                )).scalar_one_or_none()
                if proj:
                    success = result['success']
                    failed = result['failed']
                    proj.drawing_status = _resolve_drawing_status(success, failed)
                    proj.drawing_message = f'成功 {success}，失败 {failed}'
                    await db.commit()
            return
        except Exception as exc:
            last_err = exc
            if is_transient_db_error(exc) and attempt < max_retries - 1:
                wait_s = 0.5 * (attempt + 1)
                logger.warning(
                    '[后台拆图] batch=%s DB 连接失败，%ss 后重试 (%s/%s): %s',
                    batch_id,
                    wait_s,
                    attempt + 1,
                    max_retries,
                    exc,
                )
                await _asyncio.sleep(wait_s)
                continue
            logger.error(f'[后台拆图] batch={batch_id} 异常: {exc}', exc_info=True)
            sync_update_project_drawing_status(project_id, 'error', str(exc)[:500])
            return
        finally:
            await engine.dispose()

    if last_err is not None:
        logger.error(f'[后台拆图] batch={batch_id} 重试耗尽: {last_err}', exc_info=True)
        sync_update_project_drawing_status(project_id, 'error', str(last_err)[:500])


def _count_project_split_result(details: dict) -> tuple[int, int]:
    """根据 ensure_project_drawings 返回的 details 统计成功/失败数。"""
    ok_statuses = {'already_split', 'split_done'}
    success = sum(1 for item in details.values() if item.get('status') in ok_statuses)
    failed = len(details) - success
    return success, failed


async def _do_background_project_split(project_id: int):
    """独立事件循环中执行：按项目维度拆图，更新 drawing_status。"""
    from config.database import create_async_db_engine, create_async_session_local
    from module_entrust.utils.background_async import is_transient_db_error, sync_update_project_drawing_status

    max_retries = 3
    last_err: Exception | None = None

    for attempt in range(max_retries):
        engine = create_async_db_engine(echo=False)
        session_local = create_async_session_local(engine)
        try:
            async with session_local() as db:
                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == project_id)
                )).scalar_one_or_none()
                if proj and proj.drawing_status != 'splitting':
                    proj.drawing_status = 'splitting'
                    await db.commit()

                result = await ensure_project_drawings(db, project_id)
                details = result.get('details') or {}
                success, failed = _count_project_split_result(details)
                logger.info(
                    f'[后台拆图] project={project_id} 完成: 成功 {success}，失败 {failed}'
                )

                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == project_id)
                )).scalar_one_or_none()
                if proj:
                    proj.drawing_status = _resolve_drawing_status(success, failed)
                    proj.drawing_message = result.get('message') or f'成功 {success}，失败 {failed}'
                    await db.commit()
            return
        except Exception as exc:
            last_err = exc
            if is_transient_db_error(exc) and attempt < max_retries - 1:
                wait_s = 0.5 * (attempt + 1)
                logger.warning(
                    '[后台拆图] project=%s DB 连接失败，%ss 后重试 (%s/%s): %s',
                    project_id,
                    wait_s,
                    attempt + 1,
                    max_retries,
                    exc,
                )
                await _asyncio.sleep(wait_s)
                continue
            logger.error(f'[后台拆图] project={project_id} 异常: {exc}', exc_info=True)
            sync_update_project_drawing_status(project_id, 'error', str(exc)[:500])
            return
        finally:
            await engine.dispose()

    if last_err is not None:
        logger.error(f'[后台拆图] project={project_id} 重试耗尽: {last_err}', exc_info=True)
        sync_update_project_drawing_status(project_id, 'error', str(last_err)[:500])


def _run_background_split(batch_id: int, project_id: int):
    """在独立线程中运行拆图，使用自己的事件循环"""
    from module_entrust.utils.background_async import run_async_in_daemon_thread

    logger.info(f'[后台拆图线程] 启动 batch={batch_id} project={project_id}')
    run_async_in_daemon_thread(
        _do_background_split,
        batch_id,
        project_id,
        thread_name=f'bg-split-{batch_id}',
    )


def _gen_batch_no() -> str:
    return f'UP{datetime.now().strftime("%Y%m%d%H%M%S")}'


def _to_decimal(val) -> Optional[Decimal]:
    if val is None:
        return None
    try:
        return Decimal(str(val))
    except Exception:
        return None


def _to_date(val) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if not s or s == '-':
        return None
    for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d'):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


class UploadService:
    @staticmethod
    async def parse_and_create_batch(
        db: AsyncSession,
        file_content: bytes,
        filename: str,
        outsource_type: str,
        user_id: int,
        title: Optional[str] = None,
    ) -> dict:
        meta, rows = parse_outsource_excel(file_content, outsource_type)
        outsource_type = resolve_outsource_type(meta, fallback=outsource_type)

        batch = EntrustUploadBatch(
            batch_no=_gen_batch_no(),
            outsource_type=outsource_type,
            source_filename=filename,
            title=title or meta.get('project_name') or meta.get('order_no') or filename,
            status='draft',
            created_by=user_id,
        )
        db.add(batch)
        await db.flush()

        line_entities: list[EntrustUploadLine] = []
        pending_rows: list[tuple[dict, str, str]] = []
        for row in rows:
            mold_no = (row.get('mold_no') or meta.get('mold_no') or '').strip()
            part_no = (row.get('part_no') or '').strip()
            if not mold_no or not part_no:
                continue
            pending_rows.append((row, mold_no, part_no))

        cost_map = await ExternalCostService.fetch_cost_rows_batch(
            [(m, p) for _, m, p in pending_rows],
        )

        for row, mold_no, part_no in pending_rows:
            norm = normalize_mold_code(mold_no)
            cost = cost_map.get((mold_no, part_no))

            line = EntrustUploadLine(
                batch_id=batch.id,
                line_no=row.get('line_no', 0),
                mold_no=mold_no,
                mold_code_norm=norm,
                part_no=part_no,
                part_name=row.get('part_name') or (cost or {}).get('part_name'),
                material=row.get('material') or (cost or {}).get('material'),
                length_val=_to_decimal(row.get('length_val') or (cost or {}).get('length_mm')),
                width_val=_to_decimal(row.get('width_val') or (cost or {}).get('width_mm')),
                height_val=_to_decimal(row.get('height_val') or (cost or {}).get('thickness_mm')),
                qty=_to_decimal(row.get('qty') or (cost or {}).get('qty')) or Decimal('1'),
                weight_kg=_to_decimal(row.get('weight_kg') or (cost or {}).get('weight_kg')),
                heat_treatment=row.get('heat_treatment') or (cost or {}).get('heat_treatment'),
                accounting_process=row.get('accounting_process') or (cost or {}).get('accounting_process'),
                required_ship_date=_to_date(row.get('required_ship_date')),
                required_receive_date=_to_date(row.get('required_receive_date')),
                outsource_scope=outsource_type,
                in_outsource_list=False,
                cost_matched=bool(cost),
                excel_json=row.get('excel_json'),
            )

            if cost:
                line.unit_price = _to_decimal(cost.get('unit_price'))
                line.heat_treatment_fee = _to_decimal(cost.get('heat_treatment_fee'))
                line.processing_fee = _to_decimal(cost.get('processing_fee'))
                line.total_amount = _to_decimal(cost.get('total_amount'))
            elif outsource_type == 'part':
                line.unit_price = _to_decimal(row.get('unit_price'))
                line.heat_treatment_fee = _to_decimal(row.get('heat_treatment_fee'))
                line.processing_fee = _to_decimal(row.get('processing_fee'))
                line.total_amount = _to_decimal(row.get('total_amount'))

            if line.total_amount is None and line.heat_treatment_fee and line.processing_fee:
                line.total_amount = line.heat_treatment_fee + line.processing_fee

            line_entities.append(line)

        if not line_entities:
            await db.rollback()
            raise ValueError('无有效委外行')

        db.add_all(line_entities)
        await db.commit()
        await db.refresh(batch)

        return {
            'batch': await UploadService.get_batch_detail(db, batch.id),
            'line_count': len(line_entities),
            'outsource_type': outsource_type,
        }

    @staticmethod
    async def get_batch_list(
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        outsource_type: Optional[str] = None,
    ):
        stmt = select(EntrustUploadBatch)
        if outsource_type:
            stmt = stmt.where(EntrustUploadBatch.outsource_type == outsource_type)
        total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
        stmt = stmt.order_by(EntrustUploadBatch.created_at.desc())
        stmt = stmt.offset((page_num - 1) * page_size).limit(page_size)
        batches = (await db.execute(stmt)).scalars().all()
        return [UploadService._batch_to_dict(b) for b in batches], total

    @staticmethod
    async def get_batch_detail(db: AsyncSession, batch_id: int) -> Optional[dict]:
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            return None
        lines = (await db.execute(
            select(EntrustUploadLine)
            .where(EntrustUploadLine.batch_id == batch_id)
            .order_by(EntrustUploadLine.line_no, EntrustUploadLine.id)
        )).scalars().all()
        code_map = await ProcessService.get_code_map(db)
        data = UploadService._batch_to_dict(batch)
        data['lines'] = [
            UploadService._line_to_dict(l, code_map=code_map) for l in lines
        ]
        return data

    @staticmethod
    async def update_line(db: AsyncSession, line_id: int, payload: dict) -> Optional[dict]:
        line = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.id == line_id)
        )).scalar_one_or_none()
        if not line:
            return None

        for key in (
            'part_name', 'material', 'heat_treatment', 'accounting_process', 'remark',
            'mold_no', 'part_no',
        ):
            if key in payload and payload[key] is not None:
                setattr(line, key, payload[key])
        if 'mold_no' in payload:
            line.mold_code_norm = normalize_mold_code(payload['mold_no'])
        for key in ('length_val', 'width_val', 'height_val', 'qty', 'weight_kg',
                    'unit_price', 'heat_treatment_fee', 'processing_fee', 'total_amount'):
            if key in payload:
                setattr(line, key, _to_decimal(payload[key]))

        if payload.get('refresh_cost'):
            cost = await ExternalCostService.fetch_cost_row(line.mold_no, line.part_no)
            if cost:
                line.cost_matched = True
                line.unit_price = _to_decimal(cost.get('unit_price'))
                line.heat_treatment_fee = _to_decimal(cost.get('heat_treatment_fee'))
                line.processing_fee = _to_decimal(cost.get('processing_fee'))
                line.total_amount = _to_decimal(cost.get('total_amount'))
                if cost.get('weight_kg'):
                    line.weight_kg = _to_decimal(cost['weight_kg'])

        line.updated_at = datetime.now()
        await db.commit()
        await db.refresh(line)
        return UploadService._line_to_dict(line)

    @staticmethod
    async def add_line(db: AsyncSession, batch_id: int, payload: dict) -> dict:
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            raise ValueError('批次不存在')

        mold_no = payload['mold_no'].strip()
        part_no = payload['part_no'].strip()
        max_no = (await db.execute(
            select(func.coalesce(func.max(EntrustUploadLine.line_no), 0))
            .where(EntrustUploadLine.batch_id == batch_id)
        )).scalar()

        cost = await ExternalCostService.fetch_cost_row(mold_no, part_no)

        line = EntrustUploadLine(
            batch_id=batch_id,
            line_no=int(max_no) + 1,
            mold_no=mold_no,
            mold_code_norm=normalize_mold_code(mold_no),
            part_no=part_no,
            part_name=payload.get('part_name'),
            in_outsource_list=False,
            cost_matched=bool(cost),
            outsource_scope=batch.outsource_type,
        )
        if cost:
            line.unit_price = _to_decimal(cost.get('unit_price'))
            line.heat_treatment_fee = _to_decimal(cost.get('heat_treatment_fee'))
            line.processing_fee = _to_decimal(cost.get('processing_fee'))
            line.total_amount = _to_decimal(cost.get('total_amount'))
            line.weight_kg = _to_decimal(cost.get('weight_kg'))

        db.add(line)
        await db.commit()
        await db.refresh(line)
        return UploadService._line_to_dict(line)

    @staticmethod
    async def delete_line(db: AsyncSession, line_id: int) -> bool:
        line = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.id == line_id)
        )).scalar_one_or_none()
        if not line:
            return False
        await db.delete(line)
        await db.commit()
        return True

    @staticmethod
    async def delete_batch(db: AsyncSession, batch_id: int) -> bool:
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            return False
        await db.delete(batch)
        await db.commit()
        return True

    @staticmethod
    async def refresh_batch_prices(db: AsyncSession, batch_id: int) -> dict:
        lines = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch_id)
        )).scalars().all()
        cost_map = await ExternalCostService.fetch_cost_rows_batch(
            [(line.mold_no, line.part_no) for line in lines],
        )
        updated = 0
        for line in lines:
            cost = cost_map.get((line.mold_no.strip(), line.part_no.strip()))
            if cost:
                line.cost_matched = True
                line.unit_price = _to_decimal(cost.get('unit_price'))
                line.heat_treatment_fee = _to_decimal(cost.get('heat_treatment_fee'))
                line.processing_fee = _to_decimal(cost.get('processing_fee'))
                line.total_amount = _to_decimal(cost.get('total_amount'))
                updated += 1
        await db.commit()
        return {'updated': updated, 'total': len(lines)}

    @staticmethod
    async def ensure_drawings_for_batch(db: AsyncSession, batch_id: int) -> dict:
        lines = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch_id)
        )).scalars().all()
        ok, fail = 0, 0
        for line in lines:
            mold = line.mold_code_norm or normalize_mold_code(line.mold_no)
            try:
                results = await lookup_drawings(db, mold, line.part_no)
                if results and results[0].get('found'):
                    line.drawing_id = results[0]['drawing_id']
                    ok += 1
                else:
                    fail += 1
            except Exception as e:
                logger.error(f'[上传拆图] {mold}/{line.part_no}: {e}')
                fail += 1
        await db.commit()
        return {'success': ok, 'failed': fail}

    @staticmethod
    async def background_ensure_project_drawings(project_id: int) -> None:
        """启动后台线程：按项目维度拆图（无上传批次时使用）。"""
        from module_entrust.utils.background_async import run_async_in_daemon_thread

        logger.info(f'[后台拆图] project={project_id} 线程已启动')
        run_async_in_daemon_thread(
            _do_background_project_split,
            project_id,
            thread_name=f'bg-split-project-{project_id}',
        )

    @staticmethod
    async def background_ensure_drawings(batch_id: int, project_id: int) -> None:
        """启动后台线程拆图（Windows 使用 SelectorEventLoop + DB 重试）"""
        _run_background_split(batch_id, project_id)
        logger.info(f'[后台拆图] batch={batch_id} 线程已启动')

    @staticmethod
    async def create_project_from_batch(db: AsyncSession, batch_id: int, user_id: int) -> int:
        """根据上传批次自动创建项目、模具、零件，返回 project_id。"""
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            raise ValueError('批次不存在')

        lines = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch_id)
            .order_by(EntrustUploadLine.line_no)
        )).scalars().all()

        # 1. 生成项目编号
        year_suffix = datetime.now().strftime('%y')
        count = (await db.execute(select(func.count()).select_from(EntrustProject))).scalar() or 0
        project_no = f'E{year_suffix}-{count + 1:04d}'

        # 2. 创建项目
        project = EntrustProject(
            project_no=project_no,
            name=batch.title or batch.batch_no,
            customer='',
            status='pending_decision',
            drawing_status='splitting',
            created_by=user_id,
            outsource_type=batch.outsource_type or 'part',
        )
        db.add(project)
        await db.flush()

        # 3. 按 mold_no 分组创建模具
        seen_molds: dict[str, int] = {}
        sort_idx = 0
        for line in lines:
            mold_no = line.mold_no or line.mold_code_norm or ''
            if mold_no and mold_no not in seen_molds:
                sort_idx += 1
                mold = EntrustMold(
                    project_id=project.id,
                    name=mold_no,
                    sort_no=sort_idx,
                )
                db.add(mold)
                await db.flush()
                seen_molds[mold_no] = mold.id

        # 4. 为每行创建零件（L/W/T 独立存储，T 对应 Excel/成本库 height_val）
        for line in lines:
            l, w, t = line.length_val, line.width_val, line.height_val
            merged_spec = format_spec_lwt(l, w, t)

            proc_route = (line.accounting_process or '').strip() or None
            method_ids = None
            if proc_route:
                method_ids = await ProcessService.map_route_to_method_ids(db, proc_route)
            part = EntrustPart(
                project_id=project.id,
                mold_id=seen_molds.get(line.mold_no or line.mold_code_norm),
                part_no=line.part_no or '',
                part_name=line.part_name,
                material=line.material,
                qty=int(line.qty) if line.qty else 1,
                length_val=l,
                width_val=w,
                thickness_val=t,
                spec=merged_spec,
                heat_treatment=line.heat_treatment,
                accounting_process=proc_route,
                weight_kg=line.weight_kg,
                height_val=t,
                process_method_ids=method_ids if method_ids else None,
                cost_matched=1 if line.cost_matched else 0,
                unit_price=line.unit_price,
                processing_fee=line.processing_fee,
                heat_treatment_fee=line.heat_treatment_fee,
                total_amount=line.total_amount,
                required_ship_date=line.required_ship_date,
                required_receive_date=line.required_receive_date,
            )
            db.add(part)

        # 5. 关联批次和项目
        pid = project.id
        batch.project_id = pid
        await db.commit()
        logger.info(f'[上传建项目] batch={batch_id} -> project={pid} ({project_no})')
        return pid

    @staticmethod
    async def build_scope_json(db: AsyncSession, lines: list) -> list[dict]:
        from module_entrust.service.process_service import ProcessService
        scope = []
        for line in lines:
            mold = line.mold_code_norm or normalize_mold_code(line.mold_no)
            processes = await ProcessService.route_to_process_names(db, line.accounting_process)
            scope.append({
                'mold_code': mold,
                'part_no': line.part_no,
                'part_name': line.part_name,
                'material': line.material,
                'qty': float(line.qty) if line.qty else 1,
                'spec': UploadService._format_spec(line),
                'reference_unit_price': float(line.unit_price) if line.unit_price else None,
                'reference_total': float(line.total_amount) if line.total_amount else None,
                'drawing_id': line.drawing_id,
                'upload_line_id': line.id,
                'accounting_process': line.accounting_process,
                'processes': processes,
            })
        return scope

    @staticmethod
    def _format_spec(line: EntrustUploadLine) -> str:
        return format_spec_lwt(line.length_val, line.width_val, line.height_val) or ''

    @staticmethod
    async def create_inquiry_from_batch(
        db: AsyncSession,
        batch_id: int,
        project_id: int,
        title: str,
        user_id: int,
        deadline: Optional[date] = None,
        ensure_drawings: bool = True,
    ):
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            return None

        lines = (await db.execute(
            select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch_id)
        )).scalars().all()
        if not lines:
            raise ValueError('批次无明细行')

        if ensure_drawings:
            await UploadService.ensure_drawings_for_batch(db, batch_id)
            lines = (await db.execute(
                select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch_id)
            )).scalars().all()

        scope = await UploadService.build_scope_json(db, lines)
        inquiry = await InquiryService.create_inquiry(
            db,
            InquiryCreate(
                project_id=project_id,
                title=title,
                scope_json=scope,
                deadline=deadline,
            ),
            user_id,
        )

        batch.project_id = project_id
        batch.inquiry_id = inquiry.id
        batch.status = 'inquiry_created'
        batch.updated_at = datetime.now()
        await db.commit()
        await db.refresh(inquiry)

        return inquiry

    @staticmethod
    def _batch_to_dict(b: EntrustUploadBatch) -> dict:
        return {
            'id': b.id,
            'batchNo': b.batch_no,
            'outsourceType': b.outsource_type,
            'sourceFilename': b.source_filename,
            'title': b.title,
            'status': b.status,
            'projectId': b.project_id,
            'inquiryId': b.inquiry_id,
            'remark': b.remark,
            'createdAt': b.created_at.isoformat() if b.created_at else None,
            'updatedAt': b.updated_at.isoformat() if b.updated_at else None,
        }

    @staticmethod
    def _line_to_dict(l: EntrustUploadLine, code_map: dict | None = None) -> dict:
        proc = l.accounting_process
        display = ProcessService.format_route_display(proc, code_map or {}) if proc else None
        return {
            'id': l.id,
            'batchId': l.batch_id,
            'lineNo': l.line_no,
            'moldNo': l.mold_no,
            'moldCodeNorm': l.mold_code_norm,
            'partNo': l.part_no,
            'partName': l.part_name,
            'material': l.material,
            'lengthVal': float(l.length_val) if l.length_val is not None else None,
            'widthVal': float(l.width_val) if l.width_val is not None else None,
            'heightVal': float(l.height_val) if l.height_val is not None else None,
            'qty': float(l.qty) if l.qty is not None else None,
            'weightKg': float(l.weight_kg) if l.weight_kg is not None else None,
            'heatTreatment': l.heat_treatment,
            'accountingProcess': l.accounting_process,
            'accountingProcessDisplay': display or proc,
            'outsourceScope': l.outsource_scope,
            'inOutsourceList': l.in_outsource_list,
            'costMatched': l.cost_matched,
            'unitPrice': float(l.unit_price) if l.unit_price is not None else None,
            'heatTreatmentFee': float(l.heat_treatment_fee) if l.heat_treatment_fee is not None else None,
            'processingFee': float(l.processing_fee) if l.processing_fee is not None else None,
            'totalAmount': float(l.total_amount) if l.total_amount is not None else None,
            'requiredShipDate': l.required_ship_date.isoformat() if l.required_ship_date else None,
            'requiredReceiveDate': l.required_receive_date.isoformat() if l.required_receive_date else None,
            'drawingId': l.drawing_id,
            'remark': l.remark,
        }
