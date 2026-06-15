"""
委外加工 — 项目管理 Service
"""
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select, delete as sa_delete
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustProject, EntrustMold, EntrustPart, EntrustAttachment,
    EntrustUploadBatch, EntrustUploadLine, EntrustDrawing,
    EntrustOutsourceRequest, EntrustInvitation, EntrustQuotation, EntrustOutsourceOrder,
    EntrustException, EntrustProductionProgress, EntrustOperationLog,
    EntrustProductShipment, EntrustProductShipmentLine,
    EntrustMaterialShipment, EntrustMaterialShipmentLine,
)
from module_entrust.service.external_cost_service import ExternalCostService
from module_entrust.service.process_service import ProcessService
from module_entrust.service.drawing_service import latest_drawing_order, normalize_mold_code, normalize_part_code
from module_entrust.utils.spec_lwt import format_spec_lwt, parse_spec_lwt
from module_entrust.entity.vo.entrust_vo import (
    ProjectCreate, ProjectUpdate, ProjectQuery, ProjectResponse,
    MoldCreate, MoldResponse, PartCreate, PartUpdate, PartResponse,
    AttachmentResponse,
)


def _dec(val) -> Optional[Decimal]:
    if val is None:
        return None
    try:
        return Decimal(str(val))
    except Exception:
        return None


class ProjectService:
    """项目管理服务"""

    @staticmethod
    def _resolve_lwt(
        spec: Optional[str] = None,
        length_val: Optional[float] = None,
        width_val: Optional[float] = None,
        thickness_val: Optional[float] = None,
    ) -> tuple[Optional[Decimal], Optional[Decimal], Optional[Decimal], Optional[str]]:
        """统一 L/W/T 与 spec 字符串。"""
        l = Decimal(str(length_val)) if length_val is not None else None
        w = Decimal(str(width_val)) if width_val is not None else None
        t = Decimal(str(thickness_val)) if thickness_val is not None else None
        if l is None and w is None and t is None and spec:
            pl, pw, pt = parse_spec_lwt(spec)
            l, w, t = pl, pw, pt
        merged = format_spec_lwt(l, w, t)
        return l, w, t, merged

    @staticmethod
    def _apply_cost_to_part(part: EntrustPart, cost: Optional[dict]) -> None:
        if cost:
            part.cost_matched = 1
            part.unit_price = _dec(cost.get('unit_price'))
            part.processing_fee = _dec(cost.get('processing_fee'))
            part.heat_treatment_fee = _dec(cost.get('heat_treatment_fee'))
            part.total_amount = _dec(cost.get('total_amount'))
            proc = cost.get('accounting_process')
            if proc:
                part.accounting_process = str(proc).strip()[:200]
        else:
            part.cost_matched = 0

    @staticmethod
    async def _apply_accounting_process(db: AsyncSession, part: EntrustPart, route_str: str | None) -> None:
        """写入核算工艺并尝试映射为所需工艺 ID。"""
        if not route_str or not str(route_str).strip():
            return
        part.accounting_process = str(route_str).strip()[:200]
        method_ids = await ProcessService.map_route_to_method_ids(db, part.accounting_process)
        if method_ids:
            part.process_method_ids = method_ids

    @staticmethod
    def _mold_name_for_part(part: EntrustPart, mold_map: dict[int, EntrustMold]) -> str:
        if part.mold_id and part.mold_id in mold_map:
            return mold_map[part.mold_id].name or ''
        if mold_map:
            return next(iter(mold_map.values())).name or ''
        return ''

    @staticmethod
    async def _resolve_accounting_process_display(
        db: AsyncSession,
        part: EntrustPart,
        mold: EntrustMold | None,
        code_map: dict[str, dict],
    ) -> str | None:
        from module_admin.entity.do.mold_do import Mold
        from module_admin.entity.do.part_do import Part
        from module_admin.service.part_service import PartService

        raw_process = str(part.accounting_process or '').strip()
        route_code = PartService._resolve_process_text_code_route(raw_process)
        if route_code:
            return route_code

        raw_codes = ProcessService.parse_route_codes(raw_process)
        if raw_codes and all(code in code_map for code in raw_codes):
            return '-'.join(raw_codes)

        mold_no = str(getattr(mold, 'name', '') or '').strip()
        part_no = str(part.part_no or '').strip()
        if not mold_no or not part_no:
            return route_code

        normal_part = (
            await db.execute(
                select(Part)
                .outerjoin(Mold, Mold.id == Part.mold_id)
                .where(
                    Part.part_no == part_no,
                    ((Part.mold_no == mold_no) | (Mold.mold_no == mold_no)),
                    Part.is_deleted == 0,
                )
                .order_by(Part.id.desc())
            )
        ).scalars().first()
        if not normal_part:
            return await ProjectService._resolve_method_ids_code_route(
                db, part.process_method_ids, code_map, PartService,
            )
        normal_route = await PartService.resolve_part_process_code_route(db, normal_part)
        if normal_route:
            return normal_route
        return await ProjectService._resolve_method_ids_code_route(
            db, part.process_method_ids, code_map, PartService,
        )

    @staticmethod
    async def _resolve_method_ids_code_route(
        db: AsyncSession,
        process_method_ids,
        code_map: dict[str, dict],
        part_service,
    ) -> str | None:
        from module_entrust.entity.do.entrust_do import EntrustProcessMethod

        method_ids = ProjectService._normalize_process_method_ids(process_method_ids)
        if not method_ids:
            return None

        rows = (
            await db.execute(select(EntrustProcessMethod).where(EntrustProcessMethod.id.in_(method_ids)))
        ).scalars().all()
        method_name_map = {int(row.id): row.name for row in rows}
        name_to_code = {
            str(info.get('name') or '').strip(): code
            for code, info in code_map.items()
            if str(info.get('name') or '').strip()
        }

        codes: list[str] = []
        for method_id in method_ids:
            method_name = method_name_map.get(method_id)
            code = name_to_code.get(str(method_name or '').strip()) or part_service._map_known_process_token(method_name)
            if code:
                codes.append(code)
        return '-'.join(codes) if codes else None

    @staticmethod
    def _normalize_process_method_ids(process_method_ids) -> list[int]:
        if not process_method_ids:
            return []
        raw_value = process_method_ids
        if isinstance(raw_value, str):
            try:
                raw_value = json.loads(raw_value)
            except json.JSONDecodeError:
                return []
        if not isinstance(raw_value, list):
            return []

        ids: list[int] = []
        for item in raw_value:
            try:
                method_id = int(item)
            except (TypeError, ValueError):
                continue
            if method_id not in ids:
                ids.append(method_id)
        return ids

    @staticmethod
    async def _refresh_parts_cost_from_91(
        db: AsyncSession, parts: list[EntrustPart], mold_map: dict[int, EntrustMold],
    ) -> dict:
        """按模号+零件号从 91 成本库刷新零件核算价并写回 entrust_parts。"""
        part_molds: list[tuple[EntrustPart, str]] = []
        for part in parts:
            mold_name = ProjectService._mold_name_for_part(part, mold_map)
            if not mold_name or not part.part_no:
                part.cost_matched = 0
                continue
            part_molds.append((part, mold_name))

        cost_map = await ExternalCostService.fetch_cost_rows_batch(
            [(m, p.part_no) for p, m in part_molds],
        )
        matched = 0
        for part, mold_name in part_molds:
            key = (mold_name.strip(), (part.part_no or '').strip())
            cost = cost_map.get(key)
            ProjectService._apply_cost_to_part(part, cost)
            if cost:
                matched += 1
                if cost.get('accounting_process'):
                    try:
                        method_ids = await ProcessService.map_route_to_method_ids(
                            db, cost.get('accounting_process'),
                        )
                        if method_ids:
                            part.process_method_ids = method_ids
                    except Exception:
                        pass
        await db.flush()
        return {
            'total': len(parts),
            'queried': len(part_molds),
            'matched': matched,
        }

    @staticmethod
    def _part_drawing_matches(part_no: str, drawing_part_code: str, mold_code: str | None = None) -> bool:
        """与 lookup_drawings / 加工方图纸页一致的双向前缀匹配。"""
        pn = (part_no or '').strip().upper()
        pc = (drawing_part_code or '').strip().upper()
        if not pn or not pc:
            return False
        if pc.startswith(pn) or pn.startswith(pc):
            return True
        if not mold_code:
            return False
        norm_mc = normalize_mold_code(mold_code)
        norm_pn = normalize_part_code(norm_mc, part_no)
        for token in (p.strip().upper() for p in norm_pn.split(',') if p.strip()):
            if pc.startswith(token) or token.startswith(pc):
                return True
        return False

    @staticmethod
    def _part_to_response(
        part: EntrustPart,
        mold: EntrustMold | None = None,
        process_display: str | None = None,
    ) -> PartResponse:
        """在 commit 前将 ORM 转为 VO，避免异步会话过期后 MissingGreenlet。"""

        def _f(v):
            return float(v) if v is not None else None

        return PartResponse(
            id=part.id,
            project_id=part.project_id,
            mold_id=part.mold_id,
            mold_no=mold.name if mold else None,
            part_no=part.part_no,
            part_name=part.part_name,
            material=part.material,
            qty=part.qty,
            spec=part.spec,
            length_val=_f(part.length_val),
            width_val=_f(part.width_val),
            thickness_val=_f(part.thickness_val),
            cost_matched=bool(part.cost_matched),
            unit_price=_f(part.unit_price),
            processing_fee=_f(part.processing_fee),
            heat_treatment_fee=_f(part.heat_treatment_fee),
            total_amount=_f(part.total_amount),
            required_ship_date=part.required_ship_date,
            required_receive_date=part.required_receive_date,
            accounting_process=part.accounting_process,
            accounting_process_display=process_display,
            part_type=part.part_type,
            processes_json=part.processes_json,
            process_method_ids=part.process_method_ids,
            status=part.status,
            created_at=part.created_at,
            updated_at=part.updated_at,
        )

    @staticmethod
    async def get_project_list(db: AsyncSession, query: ProjectQuery, user_id: int):
        """获取项目列表"""
        # 如果有 mold_no 过滤，先查关联的项目 ID
        mold_project_ids = None
        if getattr(query, 'mold_no', None):
            from sqlalchemy import or_
            mold_keyword = query.mold_no.strip()
            # 从 entrust_molds 表查
            mold_stmt = select(EntrustMold.project_id).where(
                EntrustMold.name.ilike(f'%{mold_keyword}%')
            )
            mold_pids = list(set((await db.execute(mold_stmt)).scalars().all()))
            # 从 entrust_upload_lines 表查（排产导入的模具号）
            upload_mold_stmt = (
                select(EntrustUploadBatch.project_id)
                .join(EntrustUploadLine, EntrustUploadLine.batch_id == EntrustUploadBatch.id)
                .where(EntrustUploadLine.mold_no.ilike(f'%{mold_keyword}%'))
            )
            upload_pids = list(set((await db.execute(upload_mold_stmt)).scalars().all()))
            mold_project_ids = set(mold_pids + upload_pids)
            if not mold_project_ids:
                return [], 0

        stmt = select(EntrustProject).where(EntrustProject.id > 0)
        if getattr(query, 'project_no', None):
            stmt = stmt.where(EntrustProject.project_no.ilike(f'%{query.project_no.strip()}%'))
        if query.name:
            stmt = stmt.where(EntrustProject.name.ilike(f'%{query.name}%'))
        if query.customer:
            stmt = stmt.where(EntrustProject.customer.ilike(f'%{query.customer}%'))
        if query.status:
            stmt = stmt.where(EntrustProject.status == query.status)
        if getattr(query, 'outsource_type', None):
            stmt = stmt.where(EntrustProject.outsource_type == query.outsource_type)
        if mold_project_ids is not None:
            stmt = stmt.where(EntrustProject.id.in_(mold_project_ids))

        # 总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()

        # 分页
        offset = (query.page_num - 1) * query.page_size
        stmt = stmt.order_by(EntrustProject.created_at.desc()).offset(offset).limit(query.page_size)
        result = (await db.execute(stmt)).scalars().all()

        rows = []
        for r in result:
            row_data = ProjectResponse.model_validate(r)
            # 列表页也填充 mold_nos 汇总
            summary = await ProjectService._project_summary(db, r.id)
            row_data.mold_nos = summary.get('mold_nos')
            row_data = await ProjectService._attach_flow_status(db, r, row_data)
            rows.append(row_data)
        return rows, total

    @staticmethod
    async def _attach_flow_status(
        db: AsyncSession,
        project: EntrustProject,
        row_data: ProjectResponse,
    ) -> ProjectResponse:
        from module_ai.service.outsource_project_flow_status_service import (
            OutsourceProjectFlowStatusService,
        )

        flow = await OutsourceProjectFlowStatusService.resolve(db, project)
        return row_data.model_copy(
            update={
                'flow_status': flow.get('flowStatus'),
                'flow_status_label': flow.get('flowStatusLabel'),
                'flow_phase': flow.get('phase'),
            }
        )

    @staticmethod
    async def _project_summary(db: AsyncSession, project_id: int) -> dict:
        """汇总模号、总价、需求发货/收货日期（零件优先，否则回退上传明细）。"""
        molds = (await db.execute(
            select(EntrustMold)
            .where(EntrustMold.project_id == project_id)
            .order_by(EntrustMold.sort_no, EntrustMold.id)
        )).scalars().all()
        mold_names = [m.name for m in molds if m.name]
        mold_nos = '、'.join(dict.fromkeys(mold_names)) if mold_names else None

        agg = (await db.execute(
            select(
                func.coalesce(func.sum(EntrustPart.total_amount), 0),
                func.min(EntrustPart.required_ship_date),
                func.min(EntrustPart.required_receive_date),
            ).where(EntrustPart.project_id == project_id)
        )).one()
        total_price = float(agg[0]) if agg[0] else 0.0
        ship_date, receive_date = agg[1], agg[2]

        if ship_date is None or receive_date is None:
            batch = (await db.execute(
                select(EntrustUploadBatch).where(EntrustUploadBatch.project_id == project_id)
            )).scalar_one_or_none()
            if batch:
                lines = (await db.execute(
                    select(EntrustUploadLine).where(EntrustUploadLine.batch_id == batch.id)
                )).scalars().all()
                ship_dates = [l.required_ship_date for l in lines if l.required_ship_date]
                recv_dates = [l.required_receive_date for l in lines if l.required_receive_date]
                if ship_date is None and ship_dates:
                    ship_date = min(ship_dates)
                if receive_date is None and recv_dates:
                    receive_date = min(recv_dates)
                if not mold_nos:
                    line_molds = [l.mold_no for l in lines if l.mold_no]
                    mold_nos = '、'.join(dict.fromkeys(line_molds)) if line_molds else None

        return {
            'mold_nos': mold_nos,
            'total_price': total_price if total_price else None,
            'required_ship_date': ship_date,
            'required_receive_date': receive_date,
        }

    @staticmethod
    async def get_project_detail(db: AsyncSession, project_id: int):
        """获取项目详情（含汇总字段）"""
        stmt = select(EntrustProject).where(EntrustProject.id == project_id)
        result = (await db.execute(stmt)).scalar_one_or_none()
        if not result:
            return None
        summary = await ProjectService._project_summary(db, project_id)
        data = ProjectResponse.model_validate(result).model_dump()
        data.update(summary)
        row_data = ProjectResponse(**data)
        return await ProjectService._attach_flow_status(db, result, row_data)

    @staticmethod
    async def create_project(db: AsyncSession, data: ProjectCreate, user_id: int):
        """创建项目（自动生成项目编号）"""
        # 生成项目编号
        year_suffix = datetime.now().strftime('%y')
        count_stmt = select(func.count()).select_from(EntrustProject)
        count = (await db.execute(count_stmt)).scalar() or 0
        seq = count + 1
        project_no = f'E{year_suffix}-{seq:04d}'

        project = EntrustProject(
            project_no=project_no,
            name=data.name,
            customer=data.customer,
            deadline=data.deadline,
            unit_price=data.unit_price,
            quantity=data.quantity,
            description=data.description,
            status='pending_decision',
            created_by=user_id,
        )
        db.add(project)
        await db.flush()
        await db.commit()
        await db.refresh(project)
        return ProjectResponse.model_validate(project)

    @staticmethod
    async def update_project(db: AsyncSession, project_id: int, data: ProjectUpdate):
        """更新项目"""
        stmt = select(EntrustProject).where(EntrustProject.id == project_id)
        project = (await db.execute(stmt)).scalar_one_or_none()
        if not project:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(project, k, v)
        await db.flush()
        await db.commit()
        await db.refresh(project)
        return ProjectResponse.model_validate(project)

    @staticmethod
    async def _delete_project_orders(db: AsyncSession, project_id: int) -> None:
        """删除项目下工单及其子表（发货明细/发货单/异常/进度/日志等无级联外键需先删）"""
        order_ids = list(
            (await db.execute(
                select(EntrustOutsourceOrder.id).where(EntrustOutsourceOrder.project_id == project_id)
            )).scalars().all()
        )
        if not order_ids:
            return

        # 回退采购直发相关数据（取消直发单、改发本厂或同步采购订单）
        from module_entrust.service.material_supply_service import MaterialSupplyService
        for oid in order_ids:
            try:
                await MaterialSupplyService.cancel_purchase_direct_for_order(db, oid)
            except Exception:
                pass

        # 删除成品发货明细 → 成品发货单
        product_shipment_ids = list(
            (await db.execute(
                select(EntrustProductShipment.id).where(EntrustProductShipment.order_id.in_(order_ids))
            )).scalars().all()
        )
        if product_shipment_ids:
            await db.execute(
                sa_delete(EntrustProductShipmentLine).where(
                    EntrustProductShipmentLine.shipment_id.in_(product_shipment_ids)
                )
            )
            await db.execute(
                sa_delete(EntrustProductShipment).where(EntrustProductShipment.id.in_(product_shipment_ids))
            )

        # 删除原料发货明细 → 原料发货单
        material_shipment_ids = list(
            (await db.execute(
                select(EntrustMaterialShipment.id).where(EntrustMaterialShipment.order_id.in_(order_ids))
            )).scalars().all()
        )
        if material_shipment_ids:
            await db.execute(
                sa_delete(EntrustMaterialShipmentLine).where(
                    EntrustMaterialShipmentLine.shipment_id.in_(material_shipment_ids)
                )
            )
            await db.execute(
                sa_delete(EntrustMaterialShipment).where(EntrustMaterialShipment.id.in_(material_shipment_ids))
            )

        # 删除工单子表
        await db.execute(sa_delete(EntrustException).where(EntrustException.order_id.in_(order_ids)))
        await db.execute(
            sa_delete(EntrustProductionProgress).where(EntrustProductionProgress.order_id.in_(order_ids))
        )
        await db.execute(sa_delete(EntrustOperationLog).where(EntrustOperationLog.order_id.in_(order_ids)))
        await db.execute(sa_delete(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id.in_(order_ids)))

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: int):
        """删除项目及其关联数据（模具、零件、批次、询价、工单），不删图纸"""
        stmt = select(EntrustProject).where(EntrustProject.id == project_id)
        project = (await db.execute(stmt)).scalar_one_or_none()
        if not project:
            return False

        # 1. 删除工单（含异常、生产进度、操作日志；收发/零件行由库级 CASCADE 处理）
        #    先查工单号，删除后清理对应的原料收货 JSON 文件
        order_nos = (await db.execute(
            select(EntrustOutsourceOrder.order_no).where(EntrustOutsourceOrder.project_id == project_id)
        )).scalars().all()
        await ProjectService._delete_project_orders(db, project_id)
        if order_nos:
            from module_entrust.service.order_json_export import delete_order_json
            for order_no in order_nos:
                delete_order_json(order_no)

        # 2. 找到关联的询价单，删除报价、邀请，再删询价单
        req_ids = (await db.execute(
            select(EntrustOutsourceRequest.id).where(EntrustOutsourceRequest.project_id == project_id)
        )).scalars().all()
        if req_ids:
            inv_ids = (await db.execute(
                select(EntrustInvitation.id).where(EntrustInvitation.request_id.in_(req_ids))
            )).scalars().all()
            if inv_ids:
                await db.execute(sa_delete(EntrustQuotation).where(EntrustQuotation.invitation_id.in_(inv_ids)))
            await db.execute(sa_delete(EntrustInvitation).where(EntrustInvitation.request_id.in_(req_ids)))
            await db.execute(sa_delete(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id.in_(req_ids)))

        # 3. 删除零件
        await db.execute(sa_delete(EntrustPart).where(EntrustPart.project_id == project_id))

        # 4. 删除模具
        await db.execute(sa_delete(EntrustMold).where(EntrustMold.project_id == project_id))

        # 5. 删除上传批次明细和批次（断开 project_id 关联）
        batch_ids = (await db.execute(
            select(EntrustUploadBatch.id).where(EntrustUploadBatch.project_id == project_id)
        )).scalars().all()
        if batch_ids:
            await db.execute(sa_delete(EntrustUploadLine).where(EntrustUploadLine.batch_id.in_(batch_ids)))
            await db.execute(sa_delete(EntrustUploadBatch).where(EntrustUploadBatch.id.in_(batch_ids)))

        # 6. 删除项目附件（不删图纸表 entrust_drawings）
        await db.execute(sa_delete(EntrustAttachment).where(
            EntrustAttachment.related_type == 'project', EntrustAttachment.related_id == project_id
        ))

        # 7. 删除项目
        await db.delete(project)
        await db.flush()
        await db.commit()
        return True

    # --- 模具套 ---

    @staticmethod
    async def create_mold(db: AsyncSession, project_id: int, data: MoldCreate):
        mold = EntrustMold(
            project_id=project_id,
            name=data.name,
            sort_no=data.sort_no or 0,
            remark=data.remark,
        )
        db.add(mold)
        await db.flush()
        await db.commit()
        await db.refresh(mold)
        return MoldResponse.model_validate(mold)

    @staticmethod
    async def get_molds(db: AsyncSession, project_id: int):
        stmt = select(EntrustMold).where(EntrustMold.project_id == project_id).order_by(EntrustMold.sort_no)
        result = (await db.execute(stmt)).scalars().all()
        return [MoldResponse.model_validate(r) for r in result]

    # --- 零件 ---

    @staticmethod
    async def create_part(db: AsyncSession, project_id: int, data: PartCreate):
        l, w, t, merged_spec = ProjectService._resolve_lwt(
            data.spec, data.length_val, data.width_val, data.thickness_val,
        )
        part = EntrustPart(
            project_id=project_id,
            mold_id=data.mold_id,
            part_no=data.part_no or '',
            part_name=data.part_name,
            material=data.material,
            material_id=data.material_id,
            qty=data.qty,
            spec=merged_spec or data.spec,
            length_val=l,
            width_val=w,
            thickness_val=t,
            part_type=data.part_type,
            processes_json=data.processes,
            process_method_ids=data.process_method_ids,
        )
        db.add(part)
        await db.flush()
        await db.commit()
        await db.refresh(part)
        return ProjectService._part_to_response(part, None)

    @staticmethod
    async def get_parts(db: AsyncSession, project_id: int, refresh_cost: bool = False):
        stmt = select(EntrustPart).where(EntrustPart.project_id == project_id).order_by(EntrustPart.id)
        parts = (await db.execute(stmt)).scalars().all()
        molds = (await db.execute(
            select(EntrustMold).where(EntrustMold.project_id == project_id)
        )).scalars().all()
        mold_map = {m.id: m for m in molds}

        if refresh_cost and parts:
            await ProjectService._refresh_parts_cost_from_91(db, list(parts), mold_map)
            await db.commit()

        code_map = await ProcessService.get_code_map(db)
        out = []
        for r in parts:
            disp = await ProjectService._resolve_accounting_process_display(db, r, mold_map.get(r.mold_id), code_map)
            out.append(ProjectService._part_to_response(
                r, mold_map.get(r.mold_id), process_display=disp,
            ))

        # 图纸匹配：优先读上传批次拆图结果，再按模具+零件编号匹配图纸库
        batch = (await db.execute(
            select(EntrustUploadBatch).where(EntrustUploadBatch.project_id == project_id)
        )).scalar_one_or_none()
        if batch:
            lines = (await db.execute(
                select(EntrustUploadLine).where(
                    EntrustUploadLine.batch_id == batch.id,
                    EntrustUploadLine.drawing_id.isnot(None),
                )
            )).scalars().all()
            line_drawing_map = {
                (ln.part_no or '').strip().upper(): ln.drawing_id
                for ln in lines if ln.part_no and ln.drawing_id
            }
            for i, r in enumerate(parts):
                did = line_drawing_map.get((r.part_no or '').strip().upper())
                if did:
                    out[i].drawing_id = did

        mold_codes = list({normalize_mold_code(m.name) for m in molds if m.name})
        unmatched = [i for i, r in enumerate(parts) if not out[i].drawing_id and r.part_no]
        if mold_codes and unmatched:
            drawing_stmt = select(EntrustDrawing).where(
                EntrustDrawing.mold_code.in_(mold_codes),
                EntrustDrawing.status == 'available',
            ).order_by(*latest_drawing_order())
            drawings = (await db.execute(drawing_stmt)).scalars().all()
            for i in unmatched:
                r = parts[i]
                mold_row = mold_map.get(r.mold_id) if r.mold_id else None
                part_mold_code = normalize_mold_code(mold_row.name) if mold_row and mold_row.name else None
                matched = next(
                    (
                        d for d in drawings
                        if (not part_mold_code or d.mold_code == part_mold_code)
                        and ProjectService._part_drawing_matches(r.part_no, d.part_code, part_mold_code)
                    ),
                    None,
                )
                if matched:
                    out[i].drawing_id = matched.id

        return out

    @staticmethod
    async def refresh_parts_cost(db: AsyncSession, project_id: int) -> dict:
        """从 91 成本库刷新本项目全部零件核算价。"""
        stmt = select(EntrustPart).where(EntrustPart.project_id == project_id)
        parts = (await db.execute(stmt)).scalars().all()
        if not parts:
            return {'total': 0, 'queried': 0, 'matched': 0}
        molds = (await db.execute(
            select(EntrustMold).where(EntrustMold.project_id == project_id)
        )).scalars().all()
        mold_map = {m.id: m for m in molds}
        stats = await ProjectService._refresh_parts_cost_from_91(db, list(parts), mold_map)
        await db.commit()
        return stats

    @staticmethod
    async def update_part(db: AsyncSession, part_id: int, data: PartUpdate):
        stmt = select(EntrustPart).where(EntrustPart.id == part_id)
        part = (await db.execute(stmt)).scalar_one_or_none()
        if not part:
            return None
        update_data = data.model_dump(exclude_unset=True)
        if 'processes' in update_data:
            part.processes_json = update_data.pop('processes')
        lwt_keys = ('length_val', 'width_val', 'thickness_val', 'spec')
        if any(k in update_data for k in lwt_keys):
            l, w, t, merged = ProjectService._resolve_lwt(
                update_data.get('spec', part.spec),
                update_data.get('length_val', float(part.length_val) if part.length_val is not None else None),
                update_data.get('width_val', float(part.width_val) if part.width_val is not None else None),
                update_data.get('thickness_val', float(part.thickness_val) if part.thickness_val is not None else None),
            )
            part.length_val = l
            part.width_val = w
            part.thickness_val = t
            if merged:
                part.spec = merged
            for k in lwt_keys:
                update_data.pop(k, None)
        price_keys = ('unit_price', 'processing_fee', 'heat_treatment_fee', 'total_amount')
        price_touched = False
        for k in price_keys:
            if k in update_data:
                val = update_data.pop(k)
                setattr(part, k, _dec(val) if val is not None else None)
                price_touched = True
        if price_touched:
            has_price = any(
                getattr(part, k) is not None and getattr(part, k) != 0
                for k in price_keys
            )
            part.cost_matched = 1 if has_price else 0
        for k, v in update_data.items():
            setattr(part, k, v)
        await db.flush()
        await db.commit()
        await db.refresh(part)
        return ProjectService._part_to_response(part, None)

    # --- 附件 ---

    @staticmethod
    async def get_attachments(db: AsyncSession, related_type: str, related_id: int):
        stmt = select(EntrustAttachment).where(
            EntrustAttachment.related_type == related_type,
            EntrustAttachment.related_id == related_id,
        ).order_by(EntrustAttachment.created_at.desc())
        result = (await db.execute(stmt)).scalars().all()
        return [AttachmentResponse.model_validate(r) for r in result]

    @staticmethod
    async def add_attachment(db: AsyncSession, related_type: str, related_id: int,
                             file_name: str, file_path: str, file_size: int,
                             mime_type: str, category: str, uploaded_by: int):
        att = EntrustAttachment(
            related_type=related_type,
            related_id=related_id,
            file_name=file_name,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
            category=category,
            uploaded_by=uploaded_by,
        )
        db.add(att)
        await db.flush()
        await db.commit()
        await db.refresh(att)
        return AttachmentResponse.model_validate(att)
