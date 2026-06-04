"""
排产直推 Service：接收排产推送、查询待决策批次、决策创建项目

排产推送数据直接写入 entrust_upload_batches + entrust_upload_lines，
复用现有 upload 流水线（create_project_from_batch / 拆图 / 核算价格 / 匹配加工商）。
"""
import logging
import threading
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustProject,
    EntrustUploadBatch,
    EntrustUploadLine,
)
from module_entrust.service.drawing_service import normalize_mold_code
from module_entrust.service.upload_service import (
    UploadService,
    _run_background_split,
)

logger = logging.getLogger(__name__)


def _to_decimal(val):
    if val is None:
        return None
    try:
        return Decimal(str(val))
    except Exception:
        return None


def _parse_date(val):
    """将日期值转为 date 对象"""
    if val is None:
        return None
    from datetime import date as date_type
    if isinstance(val, date_type):
        return val
    if isinstance(val, datetime):
        return val.date()
    s = str(val).strip()[:10]
    if not s or s == '-':
        return None
    for fmt in ('%Y-%m-%d', '%Y/%m/%d'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


class SchedulingService:

    # ------------------------------------------------------------------
    # 接收排产推送数据 → 直接写入 upload 表
    # ------------------------------------------------------------------
    @staticmethod
    async def import_scheduling_data(
        db: AsyncSession,
        batch_no: str,
        outsource_type: str,
        source_system: str,
        lines_data: list[dict],
        remark: Optional[str] = None,
    ) -> dict:
        """
        接收排产推送数据，幂等写入 entrust_upload_batches + entrust_upload_lines。
        每次推送 = 一个批次 = 一个待决策的委外单。
        """
        # 幂等：batch_no 已存在则直接返回
        existing = (await db.execute(
            select(EntrustUploadBatch).where(
                EntrustUploadBatch.batch_no == batch_no
            )
        )).scalar_one_or_none()
        if existing:
            line_count = (await db.execute(
                select(func.count()).select_from(EntrustUploadLine).where(
                    EntrustUploadLine.batch_id == existing.id
                )
            )).scalar() or 0
            return {
                'batch_id': existing.id,
                'batch_no': existing.batch_no,
                'total_lines': line_count,
                'created_lines': 0,
                'skipped_lines': len(lines_data),
            }

        # 创建批次（status=draft = 待决策）
        batch = EntrustUploadBatch(
            batch_no=batch_no,
            outsource_type=outsource_type,
            source_system=source_system,
            source_filename='排产直推',
            title=remark or batch_no,
            status='draft',
            created_by=0,
            remark=remark,
        )
        db.add(batch)
        await db.flush()

        created = 0
        skipped = 0
        for idx, ld in enumerate(lines_data):
            # controller 用 by_alias=True dump，键名均为 camelCase
            callback_ref = ld.get('callbackRef') or ''
            if not callback_ref:
                skipped += 1
                continue

            # 幂等：callback_ref 已存在则跳过
            exists = (await db.execute(
                select(EntrustUploadLine.id).where(
                    EntrustUploadLine.callback_ref == callback_ref
                )
            )).scalar_one_or_none()
            if exists:
                skipped += 1
                continue

            mold_no = ld.get('moldNo') or ''
            line = EntrustUploadLine(
                batch_id=batch.id,
                line_no=idx + 1,
                mold_no=mold_no,
                mold_code_norm=ld.get('moldCodeNorm') or normalize_mold_code(mold_no),
                part_no=ld.get('partNo') or '',
                part_name=ld.get('partName'),
                material=ld.get('material'),
                length_val=_to_decimal(ld.get('length')),
                width_val=_to_decimal(ld.get('width')),
                height_val=_to_decimal(ld.get('height')),
                qty=_to_decimal(ld.get('quantity')) or Decimal('1'),
                weight_kg=_to_decimal(ld.get('weightKg')),
                heat_treatment=ld.get('heatTreatment'),
                accounting_process=ld.get('accountingProcess'),
                outsource_scope=ld.get('outsourceScope') or outsource_type,
                required_ship_date=_parse_date(ld.get('requiredShipDate')),
                required_receive_date=_parse_date(ld.get('requiredReceiveDate')),
                excel_json=ld,
                # 排产直推字段
                callback_ref=callback_ref,
                is_first_operation=ld.get('isFirstOperationOutsource'),
                is_end_operation=ld.get('isEndOperationOutsource'),
                outbound_source_type=ld.get('outboundSourceType'),
                completed_operations=ld.get('completedOperations'),
                pending_operations=ld.get('pendingOperations'),
                outsource_operations=ld.get('outsourceOperations'),
                remark=ld.get('remark'),
            )
            db.add(line)
            created += 1

        await db.commit()

        # 立即创建项目（状态 pending_decision = 待决策），推送即可在项目列表中看到
        project_id = None
        project_no = None
        if created > 0:
            try:
                project_id = await UploadService.create_project_from_batch(
                    db, batch.id, user_id=0
                )
                # 将项目状态改为 pending_decision（待决策），而不是默认的 drafted
                project = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == project_id)
                )).scalar_one_or_none()
                if project:
                    project.status = 'pending_decision'
                    project.drawing_status = 'none'
                    project_no = project.project_no
                batch.project_id = project_id
                batch.status = 'decided'
                await db.commit()
            except Exception as e:
                logger.error(f'[排产导入] 自动创建项目失败 batch={batch.id}: {e}', exc_info=True)

        return {
            'batch_id': batch.id,
            'batch_no': batch.batch_no,
            'total_lines': created + skipped,
            'created_lines': created,
            'skipped_lines': skipped,
            'project_id': project_id,
            'project_no': project_no,
        }

    # ------------------------------------------------------------------
    # 查询待决策批次列表（查 upload_batches）
    # ------------------------------------------------------------------
    @staticmethod
    async def list_batches(
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        status: Optional[str] = None,
        batch_no: Optional[str] = None,
    ) -> dict:
        query = select(EntrustUploadBatch).order_by(EntrustUploadBatch.created_at.desc())
        count_query = select(func.count()).select_from(EntrustUploadBatch)

        # 默认只看排产推送的（source_system 不为空的）
        query = query.where(EntrustUploadBatch.source_system.isnot(None))
        count_query = count_query.where(EntrustUploadBatch.source_system.isnot(None))

        if status:
            query = query.where(EntrustUploadBatch.status == status)
            count_query = count_query.where(EntrustUploadBatch.status == status)
        if batch_no:
            query = query.where(EntrustUploadBatch.batch_no.ilike(f'%{batch_no}%'))
            count_query = count_query.where(EntrustUploadBatch.batch_no.ilike(f'%{batch_no}%'))

        total = (await db.execute(count_query)).scalar() or 0
        offset = (page_num - 1) * page_size
        rows = (await db.execute(query.offset(offset).limit(page_size))).scalars().all()

        # 每个批次附带行数统计
        result_rows = []
        for b in rows:
            line_count = (await db.execute(
                select(func.count()).select_from(EntrustUploadLine).where(
                    EntrustUploadLine.batch_id == b.id
                )
            )).scalar() or 0
            result_rows.append(_batch_to_dict(b, line_count))

        return {
            'total': total,
            'rows': result_rows,
        }

    # ------------------------------------------------------------------
    # 查询批次明细行（查 upload_lines）
    # ------------------------------------------------------------------
    @staticmethod
    async def list_lines(
        db: AsyncSession,
        batch_id: int,
        page_num: int = 1,
        page_size: int = 100,
    ) -> dict:
        query = (
            select(EntrustUploadLine)
            .where(EntrustUploadLine.batch_id == batch_id)
            .order_by(EntrustUploadLine.line_no, EntrustUploadLine.id)
        )
        count_query = select(func.count()).select_from(EntrustUploadLine).where(
            EntrustUploadLine.batch_id == batch_id
        )

        total = (await db.execute(count_query)).scalar() or 0
        offset = (page_num - 1) * page_size
        rows = (await db.execute(query.offset(offset).limit(page_size))).scalars().all()

        return {
            'total': total,
            'rows': [_line_to_dict(l) for l in rows],
        }

    # ------------------------------------------------------------------
    # 决策：创建项目 + 拆图 + 核算价格 + 匹配加工商
    # ------------------------------------------------------------------
    @staticmethod
    async def decide_batch(
        db: AsyncSession,
        batch_id: int,
        user_id: int,
        title: Optional[str] = None,
    ) -> dict:
        """
        决策流程（一步到位）：
        1. create_project_from_batch → 创建项目/模具/零件
        2. 项目状态改为 confirmed
        3. 触发后台拆图
        4. 核算价格
        5. 后台匹配加工商
        """
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.id == batch_id)
        )).scalar_one_or_none()
        if not batch:
            raise ValueError('批次不存在')

        # 兼容两种场景：
        # 1. 旧流程：batch.status=draft，需要先创建项目
        # 2. 新流程：batch.status=decided，项目已自动创建（pending_decision），直接决策
        if batch.status == 'decided' and batch.project_id:
            # 新流程：项目已存在，直接获取
            project_id = batch.project_id
        elif batch.status == 'draft':
            # 旧流程：需要先创建项目
            pass
        else:
            raise ValueError(f'批次状态为 {batch.status}，不允许决策')

        # 获取明细行数
        line_count = (await db.execute(
            select(func.count()).select_from(EntrustUploadLine).where(
                EntrustUploadLine.batch_id == batch_id
            )
        )).scalar() or 0

        if line_count == 0:
            raise ValueError('批次下无明细行')

        # 如果有自定义标题，更新批次标题
        if title:
            batch.title = title

        # 步骤 1: 如果项目还没创建，先创建
        if not batch.project_id:
            project_id = await UploadService.create_project_from_batch(
                db, batch_id, user_id
            )

        # 步骤 2: 项目状态改为 confirmed
        project = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == project_id)
        )).scalar_one_or_none()
        if project:
            project.status = 'confirmed'
            project.confirmed_at = datetime.now()
            project.drawing_status = 'splitting'

        # 步骤 2.5: 批次状态改为 decided，防止重复决策
        batch.status = 'decided'
        batch.updated_at = datetime.now()

        # 步骤 3: 触发后台拆图
        await UploadService.background_ensure_drawings(batch_id, project_id)

        # 步骤 4: 核算价格
        await UploadService.refresh_batch_prices(db, batch_id)

        # 步骤 5: 后台匹配加工商（独立线程，不阻塞）
        _run_background_match(project_id)

        await db.commit()

        logger.info(
            f'[排产决策] batch={batch_id} -> project={project_id} lines={line_count}'
        )

        return {
            'project_id': project_id,
            'project_no': project.project_no if project else '',
            'total_lines': line_count,
        }


# ======================================================================
# 辅助函数
# ======================================================================

def _run_background_match(project_id: int):
    """后台线程：匹配加工商"""
    def _do_match():
        import asyncio
        from config.database import create_async_db_engine, create_async_session_local
        from module_entrust.service.match_service import MatchService

        async def _async_match():
            engine = create_async_db_engine(echo=False)
            session_local = create_async_session_local(engine)
            try:
                async with session_local() as db:
                    result = await MatchService.match_suppliers(db, project_id)
                    logger.info(f'[后台匹配] project={project_id} 完成: A={len(result.get("groups", {}).get("A", []))} B={len(result.get("groups", {}).get("B", []))}')
            except Exception as e:
                logger.error(f'[后台匹配] project={project_id} 异常: {e}', exc_info=True)
            finally:
                await engine.dispose()

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_async_match())
        finally:
            loop.close()

    t = threading.Thread(target=_do_match, daemon=True, name=f'bg-match-{project_id}')
    t.start()
    logger.info(f'[后台匹配] 线程已启动 project={project_id}')


def _batch_to_dict(batch: EntrustUploadBatch, line_count: int = 0) -> dict:
    return {
        'id': batch.id,
        'batch_no': batch.batch_no,
        'source_system': batch.source_system,
        'outsource_type': batch.outsource_type,
        'status': batch.status,
        'total_lines': line_count,
        'title': batch.title,
        'remark': batch.remark,
        'project_id': batch.project_id,
        'created_at': batch.created_at.isoformat() if batch.created_at else None,
        'updated_at': batch.updated_at.isoformat() if batch.updated_at else None,
    }


def _line_to_dict(line: EntrustUploadLine) -> dict:
    return {
        'id': line.id,
        'batch_id': line.batch_id,
        'mold_no': line.mold_no,
        'part_no': line.part_no,
        'part_name': line.part_name,
        'material': line.material,
        'length_val': float(line.length_val) if line.length_val is not None else None,
        'width_val': float(line.width_val) if line.width_val is not None else None,
        'height_val': float(line.height_val) if line.height_val is not None else None,
        'qty': float(line.qty) if line.qty is not None else None,
        'weight_kg': float(line.weight_kg) if line.weight_kg is not None else None,
        'heat_treatment': line.heat_treatment,
        'accounting_process': line.accounting_process,
        'outsource_scope': line.outsource_scope,
        'is_first_operation': line.is_first_operation,
        'is_end_operation': line.is_end_operation,
        'outbound_source_type': line.outbound_source_type,
        'completed_operations': line.completed_operations,
        'pending_operations': line.pending_operations,
        'outsource_operations': line.outsource_operations,
        'required_ship_date': line.required_ship_date.isoformat() if line.required_ship_date else None,
        'required_receive_date': line.required_receive_date.isoformat() if line.required_receive_date else None,
        'callback_ref': line.callback_ref,
        'remark': line.remark,
    }
