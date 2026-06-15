"""
委外加工 — 询价/报价 Service
"""
import logging
from datetime import date, datetime
from decimal import Decimal

logger = logging.getLogger(__name__)

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.procure_price_do import ProcureHardwarePrice, ProcurePriceApproval
from module_admin.entity.vo.procure_price_vo import ProcureHardwarePriceModel, ProcurePriceApprovalModel
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_entrust.entity.do.entrust_do import (
    EntrustOutsourceRequest, EntrustInvitation, EntrustQuotation, EntrustQuotationHistory,
    EntrustOutsourceOrder, EntrustOrderPart, EntrustSupplier, EntrustProject, EntrustDrawing,
    EntrustSupplierTodo,
)
from module_entrust.entity.vo.entrust_vo import (
    InquiryCreate, InquirySend, InquiryQuery, InquiryResponse,
    QuoteSubmit, QuoteResponse, QuoteDraftSave, QuoteDecline,
    OutsourceOrderResponse, OrderStatusTransition,
    InquiryGroupedResponse, GroupedSupplierQuote, GroupedInquiryBrief,
    DrawingBrief, QuoteHistoryBrief,
)
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
from module_entrust.service.order_fulfillment_constants import (
    ORDER_STATUS_OPEN,
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_REJECTED,
    ACTIVE_ORDER_STATUSES,
    EFFECTIVE_ORDER_STATUSES,
)
from module_entrust.service.supplier_service import SupplierService


class InquiryService:
    """询价管理服务"""

    AWARD_BLOCKED_EFFECTIVE_ORDER = '已存在有效订单，暂不可重复下单'

    @staticmethod
    def _scope_fields_from_json(scope_json) -> tuple[str, str, str, list[dict[str, str]]]:
        """从询价 scope_json 提取模具号、零件号及全部 scope 条目。"""
        if not isinstance(scope_json, list):
            return '', '', '', []
        items: list[dict[str, str]] = []
        for raw in scope_json:
            if not isinstance(raw, dict):
                continue
            mold_no = str(
                raw.get('mold_code') or raw.get('mold_no') or raw.get('moldNo') or ''
            ).strip()
            part_no = str(raw.get('part_no') or raw.get('partNo') or '').strip()
            part_name = str(raw.get('part_name') or raw.get('partName') or '').strip()
            if mold_no or part_no:
                items.append({'mold_no': mold_no, 'part_no': part_no, 'part_name': part_name})
        if len(items) == 1:
            primary = items[0]
            return primary.get('mold_no', ''), primary.get('part_no', ''), primary.get('part_name', ''), items
        molds = sorted({item['mold_no'] for item in items if item.get('mold_no')})
        parts = sorted({item['part_no'] for item in items if item.get('part_no')})
        mold_no = molds[0] if len(molds) == 1 else ''
        part_no = parts[0] if len(parts) == 1 else ''
        part_name = next((item['part_name'] for item in items if item.get('part_no') == part_no), '')
        return mold_no, part_no, part_name, items

    @staticmethod
    def _quote_decimal(value) -> Decimal | None:
        try:
            number = Decimal(str(value or 0)).quantize(Decimal('0.0001'))
        except Exception:
            return None
        return number if number > 0 else None

    @staticmethod
    def _quote_line_map(lines: list[dict] | None) -> dict[str, dict]:
        result: dict[str, dict] = {}
        for line in lines or []:
            part_no = str(line.get('part_no') or line.get('partNo') or '').strip()
            if part_no and part_no not in result:
                result[part_no] = line
        return result

    @classmethod
    async def _sync_purchase_supplier_quote_approval(
        cls,
        db: AsyncSession,
        *,
        inquiry: EntrustOutsourceRequest | None,
        invitation: EntrustInvitation,
        quote: EntrustQuotation,
        user_id: int,
    ) -> list[int]:
        scope_json = inquiry.scope_json if inquiry and isinstance(inquiry.scope_json, list) else []
        purchase_items = [
            item for item in scope_json
            if item.get('purchase_group_id') is not None and item.get('request_detail_id') is not None
        ]
        if not purchase_items:
            return []

        supplier_id = int(invitation.supplier_id)
        supplier = await ProcurePriceDao.get_supplier_by_id(db, supplier_id)
        if not supplier:
            return []

        supplier_name = getattr(supplier, 'partner_name', None)
        supplier_code = getattr(supplier, 'partner_code', None)
        line_map = cls._quote_line_map(quote.lines_json if isinstance(quote.lines_json, list) else [])
        now = datetime.now()
        approval_ids: list[int] = []
        touched_group_ids: set[int] = set()

        for item in purchase_items:
            part_no = str(item.get('part_no') or '').strip()
            line = line_map.get(part_no) or {}
            unit_price = cls._quote_decimal(line.get('unit_price') or line.get('unitPrice'))
            if unit_price is None:
                continue

            group_id = int(item.get('purchase_group_id'))
            request_detail_id = int(item.get('request_detail_id'))
            source_ref = f'split_group:{group_id}:detail:{request_detail_id}'
            material_name = str(item.get('part_name') or part_no or f'明细{request_detail_id}')

            existing_price = (
                await db.execute(
                    select(ProcureHardwarePrice).where(
                        ProcureHardwarePrice.source_ref == source_ref,
                        ProcureHardwarePrice.source_type == 'supplier_inquiry_quote',
                        ProcureHardwarePrice.supplier_id == supplier_id,
                        ProcureHardwarePrice.approval_status == 'pending',
                        ProcureHardwarePrice.is_deleted == 0,
                    ).order_by(ProcureHardwarePrice.id.desc())
                )
            ).scalars().first()

            if existing_price:
                existing_price.material_no = part_no or existing_price.material_no
                existing_price.material_name = material_name
                existing_price.specification = item.get('spec') or existing_price.specification
                existing_price.unit_price = unit_price
                existing_price.remark = f'供应商询价报价：{inquiry.order_no if inquiry else ""}'
                existing_price.updated_by = user_id
                existing_price.updated_at = now
                price_id = int(existing_price.id)
                approval = (
                    await db.execute(
                        select(ProcurePriceApproval).where(
                            ProcurePriceApproval.price_id == price_id,
                            ProcurePriceApproval.price_type == 'hardware',
                            ProcurePriceApproval.status == 'pending',
                            ProcurePriceApproval.is_deleted == 0,
                        ).order_by(ProcurePriceApproval.id.desc())
                    )
                ).scalars().first()
                if approval:
                    approval.material_no = part_no or approval.material_no
                    approval.material_name = material_name
                    approval.supplier_id = supplier_id
                    approval.supplier_name = supplier_name
                    approval.after_price = unit_price
                    approval.apply_reason = f'供应商询价报价：{inquiry.order_no if inquiry else source_ref}'
                    approval.updated_at = now
                    approval_ids.append(int(approval.id))
            else:
                hardware_price = await ProcurePriceDao.add_hardware_price(
                    db,
                    ProcureHardwarePriceModel(
                        material_no=part_no or None,
                        material_name=material_name,
                        specification=item.get('spec') or None,
                        unit_price=unit_price,
                        supplier_id=supplier_id,
                        supplier_code=supplier_code,
                        supplier_name=supplier_name,
                        effective_status='active',
                        approval_status='pending',
                        source_type='supplier_inquiry_quote',
                        source_ref=source_ref,
                        remark=f'供应商询价报价：{inquiry.order_no if inquiry else ""}',
                        created_by=user_id,
                        created_at=now,
                        updated_by=user_id,
                        updated_at=now,
                    ),
                )
                approval = await ProcurePriceDao.add_price_approval(
                    db,
                    ProcurePriceApprovalModel(
                        price_type='hardware',
                        price_id=int(hardware_price.id),
                        action_type='create',
                        material_no=hardware_price.material_no,
                        material_name=hardware_price.material_name,
                        supplier_id=supplier_id,
                        supplier_name=supplier_name,
                        before_price=None,
                        after_price=unit_price,
                        status='pending',
                        apply_reason=f'供应商询价报价：{inquiry.order_no if inquiry else source_ref}',
                        applied_by=user_id,
                        applied_at=now,
                    ),
                )
                approval_ids.append(int(approval.id))
            touched_group_ids.add(group_id)

        for group_id in touched_group_ids:
            await PurchaseRequestSplitGroupDao.update_group(
                db,
                group_id,
                {
                    'group_status': PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                    'pricing_mode': 'supplier_inquiry_quote',
                    'pricing_remark': f'供应商报价待审批: {",".join(str(item) for item in approval_ids)}',
                    'updated_by': user_id,
                    'updated_at': now,
                },
            )

        return approval_ids

    @staticmethod
    async def _has_effective_order_for_supplier(
        db: AsyncSession, project_id: int | None, supplier_id: int | None
    ) -> bool:
        if not project_id or not supplier_id:
            return False
        row = (await db.execute(
            select(EntrustOutsourceOrder.id).where(
                EntrustOutsourceOrder.project_id == project_id,
                EntrustOutsourceOrder.supplier_id == supplier_id,
                EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
            ).limit(1)
        )).scalar()
        return row is not None

    @staticmethod
    async def _effective_order_supplier_ids(db: AsyncSession, project_id: int) -> set[int]:
        rows = (await db.execute(
            select(EntrustOutsourceOrder.supplier_id).where(
                EntrustOutsourceOrder.project_id == project_id,
                EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
            )
        )).scalars().all()
        return {int(sid) for sid in rows if sid is not None}

    @staticmethod
    async def _reuse_or_create_order(
        db: AsyncSession,
        *,
        request_id: int,
        project_id: int,
        supplier_id: int,
        user_id: int,
        quotation_id: int | None = None,
        unit_price=...,
        lead_time_days: int | None = None,
        plan_delivery_date=None,
    ) -> EntrustOutsourceOrder:
        """复用同一 request_id 的已取消工单，否则新建"""
        existing = (await db.execute(
            select(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.request_id == request_id,
                EntrustOutsourceOrder.status == ORDER_STATUS_CANCELLED,
            ).limit(1)
        )).scalar_one_or_none()

        if existing:
            # 复用：更新供应商和价格信息，重置状态
            old_supplier_id = existing.supplier_id
            existing.supplier_id = supplier_id
            existing.quotation_id = quotation_id
            if unit_price is not ...:
                existing.unit_price = unit_price
            existing.lead_time_days = lead_time_days
            existing.plan_delivery_date = plan_delivery_date
            existing.status = ORDER_STATUS_OPEN
            existing.stage = 'pending_accept'
            existing.created_by = user_id
            existing.actual_delivery_date = None
            existing.quality_status = None
            existing.updated_at = datetime.now()
            # 清理旧的生产进度和工单零件行（重新接单时会重建）
            from module_entrust.entity.do.entrust_do import EntrustProductionProgress
            await db.execute(
                delete(EntrustProductionProgress).where(
                    EntrustProductionProgress.order_id == existing.id
                )
            )
            await db.execute(
                delete(EntrustOrderPart).where(EntrustOrderPart.order_id == existing.id)
            )
            # 记录操作日志
            from module_entrust.service.operation_log_service import OperationLogService
            await OperationLogService.add_log(
                db, action='reuse_cancelled_order', order_id=existing.id,
                target_type='entrust_outsource_order', target_id=existing.id,
                detail=f'复用已取消工单重新下单：原供应商ID={old_supplier_id}，新供应商ID={supplier_id}',
                operator_id=user_id,
            )
            return existing

        # 无可复用工单，创建新的
        import time
        order_no = f'EO-{int(time.time())}-{request_id:04d}'
        order = EntrustOutsourceOrder(
            request_id=request_id,
            quotation_id=quotation_id,
            supplier_id=supplier_id,
            project_id=project_id,
            order_no=order_no,
            unit_price=unit_price if unit_price is not ... else None,
            lead_time_days=lead_time_days,
            plan_delivery_date=plan_delivery_date,
            status=ORDER_STATUS_OPEN,
            stage='pending_accept',
            created_by=user_id,
        )
        return order

    @staticmethod
    def _quote_snapshot_from_quotation(
        quote: EntrustQuotation, *, is_current: bool, request_id: int | None = None,
    ) -> dict:
        return {
            'quotation_id': quote.id,
            'invitation_id': quote.invitation_id,
            'request_id': request_id,
            'unit_price': float(quote.unit_price) if quote.unit_price is not None else None,
            'lead_time_days': quote.lead_time_days,
            'delivery_date': quote.delivery_date,
            'lines_json': quote.lines_json,
            'note': quote.note,
            'quoted_at': quote.submitted_at,
            'is_current': is_current,
        }

    @staticmethod
    def _quote_snapshot_from_history(row: EntrustQuotationHistory, *, request_id: int | None = None) -> dict:
        return {
            'quotation_id': row.source_quotation_id,
            'invitation_id': row.invitation_id,
            'request_id': request_id,
            'unit_price': float(row.unit_price) if row.unit_price is not None else None,
            'lead_time_days': row.lead_time_days,
            'delivery_date': row.delivery_date,
            'lines_json': row.lines_json,
            'note': row.note,
            'quoted_at': row.submitted_at,
            'is_current': False,
        }

    @staticmethod
    async def _collect_supplier_quote_snapshots(
        db: AsyncSession, project_id: int, supplier_id: int, req_ids: list[int]
    ) -> list[dict]:
        if not req_ids:
            return []
        inv_rows = (await db.execute(
            select(EntrustInvitation).where(
                EntrustInvitation.request_id.in_(req_ids),
                EntrustInvitation.supplier_id == supplier_id,
            )
        )).scalars().all()
        snapshots: list[dict] = []
        for inv in inv_rows:
            quote = (await db.execute(
                select(EntrustQuotation).where(EntrustQuotation.invitation_id == inv.id)
            )).scalar_one_or_none()
            if quote:
                snapshots.append(InquiryService._quote_snapshot_from_quotation(
                    quote, is_current=True, request_id=inv.request_id,
                ))
            hist_rows = (await db.execute(
                select(EntrustQuotationHistory)
                .where(EntrustQuotationHistory.invitation_id == inv.id)
                .order_by(EntrustQuotationHistory.archived_at.desc())
            )).scalars().all()
            for hist in hist_rows:
                snapshots.append(InquiryService._quote_snapshot_from_history(hist, request_id=inv.request_id))
        snapshots.sort(
            key=lambda x: x['quoted_at'] or datetime.min,
            reverse=True,
        )
        return snapshots

    @staticmethod
    async def _archive_quotation(
        db: AsyncSession,
        quote: EntrustQuotation,
        *,
        project_id: int | None,
        supplier_id: int | None,
        archived_at: datetime,
    ) -> None:
        db.add(EntrustQuotationHistory(
            invitation_id=quote.invitation_id,
            project_id=project_id,
            supplier_id=supplier_id,
            source_quotation_id=quote.id,
            unit_price=quote.unit_price,
            lead_time_days=quote.lead_time_days,
            delivery_date=quote.delivery_date,
            note=quote.note,
            lines_json=quote.lines_json,
            submitted_by=quote.submitted_by,
            submitted_at=quote.submitted_at,
            archived_at=archived_at,
        ))

    @staticmethod
    async def _format_delivery_date_label(db: AsyncSession, inquiry: EntrustOutsourceRequest) -> str:
        """交期展示为需求收货日期（询价单 delivery_date 或项目零件汇总）。"""
        d = inquiry.delivery_date
        if not d and inquiry.project_id:
            from module_entrust.service.project_service import ProjectService
            summary = await ProjectService._project_summary(db, inquiry.project_id)
            d = summary.get('required_receive_date')
        if d:
            return d.isoformat()[:10] if hasattr(d, 'isoformat') else str(d)[:10]
        return '未设置'

    @staticmethod
    async def create_inquiry(db: AsyncSession, data: InquiryCreate, user_id: int):
        inquiry = EntrustOutsourceRequest(
            project_id=data.project_id,
            title=data.title,
            scope_json=data.scope_json,
            deadline=data.deadline,
            status='draft',
            created_by=user_id,
            customer_name=data.customer_name,
            customer_contact=data.customer_contact,
            customer_phone=data.customer_phone,
            order_no=data.order_no,
            inquiry_date=data.inquiry_date,
            delivery_date=data.delivery_date,
            material_preparation=data.material_preparation or 'our_side',
        )
        db.add(inquiry)
        await db.flush()
        await db.commit()
        await db.refresh(inquiry)
        return InquiryResponse.model_validate(inquiry)

    @staticmethod
    async def get_inquiry_list(db: AsyncSession, query: InquiryQuery):
        stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id > 0)
        if query.project_id:
            stmt = stmt.where(EntrustOutsourceRequest.project_id == query.project_id)
        if query.status:
            stmt = stmt.where(EntrustOutsourceRequest.status == query.status)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()

        offset = (query.page_num - 1) * query.page_size
        stmt = stmt.order_by(EntrustOutsourceRequest.created_at.desc()).offset(offset).limit(query.page_size)
        result = (await db.execute(stmt)).scalars().all()

        rows = [InquiryResponse.model_validate(r) for r in result]
        return rows, total

    @staticmethod
    async def get_inquiry_detail(db: AsyncSession, inquiry_id: int):
        stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == inquiry_id)
        result = (await db.execute(stmt)).scalar_one_or_none()
        if not result:
            return None
        return InquiryResponse.model_validate(result)

    @staticmethod
    async def delete_inquiry(db: AsyncSession, inquiry_id: int):
        """删除询价单"""
        stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == inquiry_id)
        inquiry = (await db.execute(stmt)).scalar_one_or_none()
        if not inquiry:
            return None
        await db.delete(inquiry)
        await db.commit()
        return True

    @staticmethod
    async def send_inquiry(db: AsyncSession, inquiry_id: int, data: InquirySend):
        """发送询价邀请给多个加工方（跳过已存在待回复邀请的加工方）"""
        stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == inquiry_id)
        inquiry = (await db.execute(stmt)).scalar_one_or_none()
        if not inquiry:
            return None

        # ---- 发送前自动查找/拆图，将 drawing_id 写入 scope_json ----
        await InquiryService._ensure_drawings(db, inquiry)

        from module_entrust.service.process_service import ProcessService
        inquiry.scope_json = await ProcessService.enrich_scope_json(
            db, inquiry.scope_json, inquiry.project_id,
        )

        # 查询该供应商在该项目中已有的待回复邀请
        project_id = inquiry.project_id
        existing_stmt = (
            select(EntrustInvitation)
            .join(EntrustOutsourceRequest, EntrustInvitation.request_id == EntrustOutsourceRequest.id)
            .where(
                EntrustOutsourceRequest.project_id == project_id,
                EntrustInvitation.supplier_id.in_(data.supplier_ids),
                EntrustInvitation.status.in_(('sent', 'draft_quoted')),
            )
        )
        existing_invs = (await db.execute(existing_stmt)).scalars().all()
        # 已有待回复的 supplier_ids
        pending_supplier_ids = {inv.supplier_id for inv in existing_invs}

        now = datetime.now()
        skipped = []
        new_invitations: list[tuple[int, EntrustInvitation]] = []
        for sid in data.supplier_ids:
            if sid in pending_supplier_ids:
                skipped.append(sid)
                continue
            inv = EntrustInvitation(
                request_id=inquiry_id,
                supplier_id=sid,
                status='sent',
                sent_at=now,
            )
            db.add(inv)
            new_invitations.append((sid, inv))

        if not skipped or len(skipped) < len(data.supplier_ids):
            inquiry.status = 'sent'
        await db.flush()

        if new_invitations:
            from module_entrust.service.todo_service import SupplierTodoService

            await SupplierTodoService.ensure_schema(db)
            project = (
                await db.execute(select(EntrustProject).where(EntrustProject.id == project_id))
            ).scalar_one_or_none() if project_id else None
            project_no = project.project_no if project else ''
            inquiry_title = inquiry.title or f'询价 {project_no or inquiry_id}'
            supplier_ids_for_todo = [sid for sid, _ in new_invitations]
            supplier_rows = (
                await db.execute(
                    select(EntrustSupplier).where(EntrustSupplier.id.in_(supplier_ids_for_todo))
                )
            ).scalars().all()
            supplier_name_map = {row.id: row.name for row in supplier_rows}
            creator_id = int(inquiry.created_by or 0)
            due_at = (
                datetime.combine(inquiry.deadline, datetime.min.time())
                if inquiry.deadline else None
            )
            for sid, inv in new_invitations:
                db.add(
                    EntrustSupplierTodo(
                        supplier_id=sid,
                        todo_type='inquiry_response',
                        title=f'询价回复：{inquiry_title}',
                        description=f'项目 {project_no or "—"} 询价，截止 {inquiry.deadline or "—"}',
                        ref_type='invitation',
                        ref_id=inquiry_id,
                        status='pending',
                        due_at=due_at,
                        payload={
                            'projectNo': project_no,
                            'inquiryId': inquiry_id,
                            'invitationId': inv.id,
                            'inquiryTitle': inquiry_title,
                            'supplierName': supplier_name_map.get(sid, f'加工方#{sid}'),
                        },
                        created_by=creator_id,
                    )
                )

        ws_list: list[dict | None] = []
        our_uid = inquiry.created_by
        if our_uid:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            for sid, inv in new_invitations:
                p = await ChatNotifyService.notify_inquiry_supplier(
                    db,
                    inquiry_id=inquiry_id,
                    project_id=project_id,
                    supplier_id=sid,
                    our_user_id=int(our_uid),
                    actor_user_id=int(our_uid),
                    actor_side='our',
                    content='【系统】收到新的询价邀请，请及时查看并报价',
                    event='inquiry_sent',
                    extra={'invitation_id': inv.id, 'project_id': project_id},
                )
                if p:
                    ws_list.append(p)

        # 在 commit 前缓存 scope_json，避免 commit 后 inquiry 对象属性过期触发 greenlet 错误
        cached_scope_json = list(inquiry.scope_json) if inquiry.scope_json else None
        cached_inquiry_id = inquiry.id

        await db.commit()
        if ws_list:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            await ChatNotifyService.push_all_after_commit(ws_list)

        # ---- 后台异步生成合并图纸（不阻塞发送请求）----
        if cached_scope_json and len([item for item in cached_scope_json if item.get('drawing_id')]) >= 2:
            import asyncio
            from module_entrust.service.drawing_service import merge_scope_drawings
            from config.database import async_engine
            from sqlalchemy.ext.asyncio import async_sessionmaker

            _scope = list(cached_scope_json)

            async def _bg_merge():
                SessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)
                async with SessionLocal() as bg_db:
                    try:
                        await merge_scope_drawings(bg_db, _scope, cached_inquiry_id)
                    except Exception as e:
                        logger.error(f'[后台合并图纸] 失败: {e}', exc_info=True)

            asyncio.create_task(_bg_merge())

        return {'skipped': skipped}

    @staticmethod
    async def _ensure_drawings(db: AsyncSession, inquiry):
        """
        发送询价前，遍历 scope_json 中每个零件，
        用 mold_code + part_no 查图纸库 → 没有则去D盘找原图拆图 → drawing_id 写回 scope_json
        """
        from module_entrust.service.drawing_service import lookup_drawings

        scope_json = inquiry.scope_json
        if not scope_json or not isinstance(scope_json, list):
            return

        updated = False
        for item in scope_json:
            mold_code = item.get('mold_code', '')
            part_no = item.get('part_no', '')
            if not mold_code or not part_no:
                continue

            # 已有 drawing_id 则跳过
            if item.get('drawing_id'):
                continue

            try:
                results = await lookup_drawings(db, mold_code, part_no)
                if results and results[0].get('found'):
                    item['drawing_id'] = results[0]['drawing_id']
                    updated = True
                    logger.info(f'[询价图纸] {mold_code}/{part_no} → drawing_id={results[0]["drawing_id"]}')
                else:
                    msg = results[0].get('message', '未找到') if results else '未找到'
                    logger.warning(f'[询价图纸] {mold_code}/{part_no} 未找到: {msg}')
            except Exception as e:
                logger.error(f'[询价图纸] {mold_code}/{part_no} 查找异常: {e}')

        if updated:
            inquiry.scope_json = list(scope_json)  # 触发 SQLAlchemy 检测 JSON 变更
            await db.flush()

    @staticmethod
    async def get_invitations(db: AsyncSession, inquiry_id: int):
        """获取询价单的邀请列表（含供应商名称、报价信息、拒绝备注）"""
        stmt = (
            select(EntrustInvitation, EntrustSupplier.name, EntrustSupplier.contact_name, EntrustSupplier.contact_phone)
            .join(EntrustSupplier, EntrustInvitation.supplier_id == EntrustSupplier.id)
            .where(EntrustInvitation.request_id == inquiry_id)
        )
        result = (await db.execute(stmt)).all()

        items = []
        for inv, supplier_name, contact_name, contact_phone in result:
            item = {
                'id': inv.id,
                'supplier_id': inv.supplier_id,
                'supplier_name': supplier_name,
                'supplier_contact': contact_name,
                'supplier_phone': contact_phone,
                'status': inv.status,
                'sent_at': inv.sent_at.isoformat() if inv.sent_at else None,
                'quoted_at': inv.quoted_at.isoformat() if inv.quoted_at else None,
                'decline_remark': inv.decline_remark,
                'quotation': None,
                'draft_quote_json': inv.draft_quote_json,
            }
            if inv.status == 'quoted':
                q_stmt = select(EntrustQuotation).where(EntrustQuotation.invitation_id == inv.id)
                q = (await db.execute(q_stmt)).scalar_one_or_none()
                if q:
                    item['quotation'] = QuoteResponse.model_validate(q).model_dump()
            items.append(item)
        return items

    @staticmethod
    async def save_draft_quote(db: AsyncSession, invitation_id: int, data: QuoteDraftSave):
        """加工方保存报价草稿（可反复修改）"""
        stmt = select(EntrustInvitation).where(EntrustInvitation.id == invitation_id)
        invitation = (await db.execute(stmt)).scalar_one_or_none()
        if not invitation:
            return None
        invitation.draft_quote_json = data.draft_quote_json
        if invitation.status == 'sent':
            invitation.status = 'draft_quoted'
        await db.flush()
        await db.commit()
        return True

    @staticmethod
    async def submit_quote(db: AsyncSession, invitation_id: int, data: QuoteSubmit, user_id: int):
        """加工方提交报价（同一邀请再次报价时归档上一版）"""
        stmt = select(EntrustInvitation).where(EntrustInvitation.id == invitation_id)
        invitation = (await db.execute(stmt)).scalar_one_or_none()
        if not invitation:
            return None

        req_stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == invitation.request_id)
        inquiry = (await db.execute(req_stmt)).scalar_one_or_none()
        project_id = inquiry.project_id if inquiry else None
        supplier_id = invitation.supplier_id

        now = datetime.now()
        parsed_delivery_date = None
        if data.delivery_date:
            try:
                parsed_delivery_date = date.fromisoformat(data.delivery_date)
            except (ValueError, TypeError):
                pass
        existing = (await db.execute(
            select(EntrustQuotation).where(EntrustQuotation.invitation_id == invitation_id)
        )).scalar_one_or_none()
        if existing:
            await InquiryService._archive_quotation(
                db, existing, project_id=project_id, supplier_id=supplier_id, archived_at=now,
            )
            existing.unit_price = data.unit_price
            existing.lead_time_days = data.lead_time_days
            existing.delivery_date = parsed_delivery_date
            existing.note = data.note
            existing.lines_json = data.lines
            existing.submitted_by = user_id
            existing.submitted_at = now
            quote = existing
        else:
            quote = EntrustQuotation(
                invitation_id=invitation_id,
                unit_price=data.unit_price,
                lead_time_days=data.lead_time_days,
                delivery_date=parsed_delivery_date,
                note=data.note,
                lines_json=data.lines,
                submitted_by=user_id,
                submitted_at=now,
            )
            db.add(quote)

        invitation.status = 'quoted'
        invitation.quoted_at = now

        if inquiry and inquiry.status == 'sent':
            inquiry.status = 'quoted'

        await db.flush()
        await InquiryService._sync_purchase_supplier_quote_approval(
            db,
            inquiry=inquiry,
            invitation=invitation,
            quote=quote,
            user_id=user_id,
        )

        ws = None
        if inquiry:
            our_uid = inquiry.created_by
            if our_uid:
                from module_entrust.service.chat_notify_service import ChatNotifyService
                delivery_label = await InquiryService._format_delivery_date_label(db, inquiry)
                ws = await ChatNotifyService.notify_inquiry_supplier(
                    db,
                    inquiry_id=inquiry.id,
                    project_id=inquiry.project_id,
                    supplier_id=invitation.supplier_id,
                    our_user_id=int(our_uid),
                    actor_user_id=user_id,
                    actor_side='supplier',
                    content=(
                        f'【系统】加工方已提交报价：单价 ¥{data.unit_price}，'
                        f'交期 {delivery_label}'
                    ),
                    event='quote_submitted',
                    extra={
                        'quotation_id': quote.id,
                        'unit_price': data.unit_price,
                        'project_id': inquiry.project_id,
                        'inquiry_id': inquiry.id,
                        'delivery_date': delivery_label if delivery_label != '未设置' else None,
                    },
                )

        if inquiry:
            try:
                from module_entrust.service.todo_service import SupplierTodoService

                delivery_label = await InquiryService._format_delivery_date_label(db, inquiry)
                project_no = None
                if inquiry.project_id:
                    project = (
                        await db.execute(
                            select(EntrustProject).where(EntrustProject.id == inquiry.project_id)
                        )
                    ).scalar_one_or_none()
                    project_no = project.project_no if project else None
                notified = await SupplierTodoService.complete_inquiry_response_on_quote(
                    db,
                    inquiry_id=int(inquiry.id),
                    supplier_id=int(supplier_id),
                    invitation_id=int(invitation.id),
                    project_no=project_no,
                    response_data={
                        'unit_price': data.unit_price,
                        'quotation_id': int(quote.id),
                        'delivery_date': delivery_label if delivery_label != '未设置' else None,
                    },
                )
                if not notified:
                    await InquiryService._create_agent_notification_for_quote(
                        db,
                        inquiry=inquiry,
                        invitation=invitation,
                        quote=quote,
                        unit_price=data.unit_price,
                        commit=False,
                    )
            except Exception as e:
                logger.warning(f'[agent-notify] 报价待办完成/Agent 通知失败: {e}')

        await db.commit()
        if ws:
            from module_entrust.service.chat_notify_service import ChatNotifyService
            await ChatNotifyService.push_after_commit(ws)
            # 额外通知所有采购主管（确保即使不是询价创建者也能收到报价提醒）
            try:
                from module_admin.entity.do.user_do import SysUser, SysUserRole, SysRole
                manager_uids = (await db.execute(
                    select(SysUser.user_id).join(SysUserRole, SysUser.user_id == SysUserRole.user_id)
                    .join(SysRole, SysUserRole.role_id == SysRole.role_id)
                    .where(SysRole.role_key == 'purchase_manager', SysUser.status == '0', SysUser.del_flag == '0')
                )).scalars().all()
                creator_id = int(our_uid) if our_uid else 0
                extra_payloads = []
                for uid in manager_uids:
                    uid = int(uid)
                    if uid == creator_id:
                        continue  # 询价创建者已收到通知
                    p = await ChatNotifyService.notify_inquiry_supplier(
                        db,
                        inquiry_id=inquiry.id,
                        project_id=inquiry.project_id,
                        supplier_id=invitation.supplier_id,
                        our_user_id=uid,
                        actor_user_id=user_id,
                        actor_side='supplier',
                        content=(
                            f'【系统】加工方已提交报价：单价 ¥{data.unit_price}，'
                            f'交期 {delivery_label}'
                        ),
                        event='quote_submitted',
                        extra={
                            'quotation_id': quote.id,
                            'unit_price': data.unit_price,
                            'project_id': inquiry.project_id,
                            'inquiry_id': inquiry.id,
                            'delivery_date': delivery_label if delivery_label != '未设置' else None,
                        },
                    )
                    if p:
                        extra_payloads.append(p)
                if extra_payloads:
                    await db.commit()
                for p in extra_payloads:
                    await ChatNotifyService.push_after_commit(p)
            except Exception as e:
                await db.rollback()
                logger.warning(f'[报价通知] 推送给采购主管失败: {e}')
        await db.refresh(quote)
        if inquiry:
            try:
                await InquiryService._notify_outsource_ai_quote_submitted(
                    db,
                    inquiry=inquiry,
                    invitation=invitation,
                    quote=quote,
                    unit_price=data.unit_price,
                )
            except Exception as e:
                logger.warning(f'[outsource-ai] 报价推送到委外 AI 失败: {e}')
        return QuoteResponse.model_validate(quote)

    @staticmethod
    async def _notify_outsource_ai_quote_submitted(
        db: AsyncSession,
        *,
        inquiry: EntrustOutsourceRequest,
        invitation: EntrustInvitation,
        quote: EntrustQuotation,
        unit_price,
    ) -> None:
        from module_ai.service.outsource_ai_adapter import OutsourceAiAdapter

        project = None
        if inquiry.project_id:
            project = (await db.execute(
                select(EntrustProject).where(EntrustProject.id == inquiry.project_id)
            )).scalar_one_or_none()
        supplier = (await db.execute(
            select(EntrustSupplier).where(EntrustSupplier.id == invitation.supplier_id)
        )).scalar_one_or_none()
        delivery_label = await InquiryService._format_delivery_date_label(db, inquiry)
        payload = OutsourceAiAdapter.build_quote_notification_payload(
            quotation_id=int(quote.id),
            invitation_id=int(invitation.id),
            inquiry_id=int(inquiry.id),
            project_id=int(inquiry.project_id) if inquiry.project_id else None,
            project_no=project.project_no if project else None,
            project_name=project.name if project else None,
            supplier_id=int(invitation.supplier_id),
            supplier_name=supplier.name if supplier else None,
            unit_price=unit_price if unit_price is not None else quote.unit_price,
            delivery_label=delivery_label if delivery_label != '未设置' else None,
            quoted_at=quote.submitted_at,
        )
        await OutsourceAiAdapter.notify_quote_submitted(payload)

    @staticmethod
    async def _create_agent_notification_for_quote(
        db: AsyncSession,
        *,
        inquiry: EntrustOutsourceRequest,
        invitation: EntrustInvitation,
        quote: EntrustQuotation,
        unit_price,
        commit: bool = True,
    ) -> None:
        """报价提交后，为询价创建者 + 所有采购主管写入 Agent 通知记录。

        通知会被 Agent 前端轮询拉取并渲染到 AI 对话窗口，让采购人员看到
        「XX 加工商已报价」系统消息 + 下一步快捷按钮。
        """
        from module_ai.service.agent_notification_service import AgentNotificationService
        from module_admin.entity.do.user_do import SysUser, SysUserRole, SysRole

        project = None
        if inquiry.project_id:
            project = (await db.execute(
                select(EntrustProject).where(EntrustProject.id == inquiry.project_id)
            )).scalar_one_or_none()
        supplier = (await db.execute(
            select(EntrustSupplier).where(EntrustSupplier.id == invitation.supplier_id)
        )).scalar_one_or_none()
        delivery_label = await InquiryService._format_delivery_date_label(db, inquiry)
        supplier_name = supplier.name if supplier else f'加工商#{invitation.supplier_id}'
        project_no = project.project_no if project else None
        unit_price_label = f'¥{unit_price}' if unit_price is not None else '未填写'

        # 拉取所有采购主管 user_id
        manager_uids: list[int] = []
        outsource_manager_uids: list[int] = []
        try:
            rows = (await db.execute(
                select(SysUser.user_id)
                .join(SysUserRole, SysUser.user_id == SysUserRole.user_id)
                .join(SysRole, SysUserRole.role_id == SysRole.role_id)
                .where(
                    SysRole.role_key == 'purchase_manager',
                    SysUser.status == '0',
                    SysUser.del_flag == '0',
                )
            )).scalars().all()
            manager_uids = [int(u) for u in rows if u]
            outsource_rows = (await db.execute(
                select(SysUser.user_id)
                .join(SysUserRole, SysUser.user_id == SysUserRole.user_id)
                .join(SysRole, SysUserRole.role_id == SysRole.role_id)
                .where(
                    SysRole.role_key.in_([
                        'outsource_manager',
                        'outsource_supervisor',
                        'production_outsource_manager',
                    ]),
                    SysUser.status == '0',
                    SysUser.del_flag == '0',
                )
            )).scalars().all()
            outsource_manager_uids = [int(u) for u in outsource_rows if u]
        except Exception as e:
            logger.warning(f'[agent-notify] 拉取采购/委外主管失败: {e}')

        # 目标用户：询价创建者 + 采购主管 + 委外主管（去重）
        creator_id = int(inquiry.created_by) if inquiry.created_by else 0
        target_user_ids = sorted({
            uid for uid in ([creator_id] + manager_uids + outsource_manager_uids) if uid
        })
        if not target_user_ids:
            logger.warning(
                f'[agent-notify] inquiry={inquiry.id} 无目标用户（无创建者、无采购主管），跳过'
            )
            return

        # 统一 payload（含 uiActions，供 Agent 前端渲染快捷按钮）
        prompt = f'{project_no} 查看报价' if project_no else '查看报价'
        payload = {
            'quotationId': int(quote.id),
            'invitationId': int(invitation.id),
            'inquiryId': int(inquiry.id),
            'projectId': int(inquiry.project_id) if inquiry.project_id else None,
            'projectNo': project_no,
            'projectName': project.name if project else None,
            'supplierId': int(invitation.supplier_id) if invitation.supplier_id else None,
            'supplierName': supplier_name,
            'unitPrice': float(unit_price) if unit_price is not None else None,
            'deliveryDate': delivery_label if delivery_label != '未设置' else None,
            'quotedAt': quote.submitted_at.isoformat() if quote.submitted_at else None,
            'uiActions': [
                {
                    'id': f'view-quote-{quote.id}',
                    'title': f'查看 {supplier_name} 报价',
                    'description': '查看完整报价详情并定标',
                    'actionType': 'chat.suggested_question.send',
                    'prompt': prompt,
                    'riskLevel': 'low',
                },
            ],
        }
        title = f'加工商 {supplier_name} 已提交报价'
        message = (
            f'项目 {project_no or "未关联"} 收到 {supplier_name} 的报价：'
            f'单价 {unit_price_label}'
            + (f'，交期 {delivery_label}' if delivery_label != '未设置' else '')
            + '。点击下方按钮查看完整报价。'
        )

        for uid in target_user_ids:
            try:
                notification = await AgentNotificationService.create_notification(
                    db,
                    target_user_id=uid,
                    supplier_id=int(invitation.supplier_id) if invitation.supplier_id else None,
                    supplier_name=supplier_name,
                    notification_type='quotation_submitted',
                    title=title,
                    message=message,
                    payload=payload,
                )
                if notification.id:
                    enriched_actions = []
                    for item in payload.get('uiActions') or []:
                        if not isinstance(item, dict):
                            continue
                        enriched = dict(item)
                        enriched['notificationId'] = int(notification.id)
                        enriched['messageId'] = f'assistant:agent-notify:{notification.id}'
                        enriched_actions.append(enriched)
                    notification.payload = {**payload, 'uiActions': enriched_actions}
                    await db.flush()
            except Exception as e:
                logger.warning(f'[agent-notify] 写入 user={uid} 通知失败: {e}')

        if commit:
            try:
                await db.commit()
            except Exception as e:
                logger.warning(f'[agent-notify] 通知 commit 失败: {e}')
        else:
            await db.flush()

        logger.info(
            f'[agent-notify] 报价通知已写入 {len(target_user_ids)} 个用户 '
            f'(inquiry={inquiry.id}, supplier={supplier_name})'
        )

    @staticmethod
    async def decline_invitation(db: AsyncSession, invitation_id: int, data: QuoteDecline):
        """加工方拒绝询价"""
        stmt = select(EntrustInvitation).where(EntrustInvitation.id == invitation_id)
        invitation = (await db.execute(stmt)).scalar_one_or_none()
        if not invitation:
            return None
        invitation.status = 'declined'
        invitation.decline_remark = data.decline_remark
        invitation.quoted_at = datetime.now()
        await db.flush()
        try:
            from module_entrust.service.todo_service import SupplierTodoService

            project_no = None
            inquiry = (
                await db.execute(
                    select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == invitation.request_id)
                )
            ).scalar_one_or_none()
            if inquiry and inquiry.project_id:
                project = (
                    await db.execute(
                        select(EntrustProject).where(EntrustProject.id == inquiry.project_id)
                    )
                ).scalar_one_or_none()
                project_no = project.project_no if project else None
            await SupplierTodoService.complete_inquiry_response_on_quote(
                db,
                inquiry_id=int(invitation.request_id),
                supplier_id=int(invitation.supplier_id),
                invitation_id=int(invitation.id),
                project_no=project_no,
                response_data={
                    'declined': True,
                    'decline_remark': data.decline_remark,
                },
            )
        except Exception as e:
            logger.warning(f'[todo] 拒绝询价待办自动完成失败: {e}')
        await db.commit()
        return True

    @staticmethod
    async def award_inquiry(db: AsyncSession, inquiry_id: int, quotation_id: int, user_id: int):
        """确认下单：将询价单授予某个报价，等待加工商接单"""
        inquiry_stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == inquiry_id)
        inquiry = (await db.execute(inquiry_stmt)).scalar_one_or_none()
        if not inquiry:
            return None

        quote_stmt = select(EntrustQuotation).where(EntrustQuotation.id == quotation_id)
        quote = (await db.execute(quote_stmt)).scalar_one_or_none()
        if not quote:
            return None

        inv_stmt = select(EntrustInvitation).where(EntrustInvitation.id == quote.invitation_id)
        invitation = (await db.execute(inv_stmt)).scalar_one_or_none()
        supplier_id = invitation.supplier_id if invitation else None
        if await InquiryService._has_effective_order_for_supplier(db, inquiry.project_id, supplier_id):
            raise ValueError(InquiryService.AWARD_BLOCKED_EFFECTIVE_ORDER)

        # 将加工商报价的交付日期写入工单计划交付日期
        plan_delivery = None
        if quote.delivery_date:
            plan_delivery = datetime.combine(quote.delivery_date, datetime.min.time())

        # 复用已取消工单或创建新工单
        order = await InquiryService._reuse_or_create_order(
            db,
            request_id=inquiry_id,
            project_id=inquiry.project_id,
            supplier_id=invitation.supplier_id if invitation else None,
            user_id=user_id,
            quotation_id=quotation_id,
            unit_price=quote.unit_price,
            lead_time_days=quote.lead_time_days,
            plan_delivery_date=plan_delivery,
        )
        # 从项目继承委外类型
        if inquiry.project_id:
            proj = (await db.execute(
                select(EntrustProject).where(EntrustProject.id == inquiry.project_id)
            )).scalar_one_or_none()
            if proj and proj.outsource_type:
                order.outsource_type = proj.outsource_type
        db.add(order)

        inquiry.status = 'awarded'
        inquiry.winning_quote_id = quotation_id
        inquiry.closed_at = datetime.now()
        await db.flush()

        from module_entrust.service.chat_notify_service import ChatNotifyService
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=user_id,
            actor_side='our',
            content=f'【系统】您有新的委外工单待接单：{order.order_no}',
            event='order_pending_accept',
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(order)
        return OutsourceOrderResponse.model_validate(order)

    @staticmethod
    async def assign_order_by_supplier(
        db: AsyncSession,
        project_id: int,
        supplier_id: int,
        unit_price: float | None,
        user_id: int,
    ):
        """按加工方直接生成待接单工单（不依赖报价单）"""
        inquiry = (await db.execute(
            select(EntrustOutsourceRequest)
            .where(EntrustOutsourceRequest.project_id == project_id)
            .order_by(EntrustOutsourceRequest.created_at.desc())
            .limit(1)
        )).scalar_one_or_none()
        if not inquiry:
            raise ValueError('该项目尚无询价单，请先发送询价')

        if await InquiryService._has_effective_order_for_supplier(db, project_id, supplier_id):
            raise ValueError(InquiryService.AWARD_BLOCKED_EFFECTIVE_ORDER)

        inv = (await db.execute(
            select(EntrustInvitation).where(
                EntrustInvitation.request_id == inquiry.id,
                EntrustInvitation.supplier_id == supplier_id,
            ).order_by(EntrustInvitation.sent_at.desc())
            .limit(1)
        )).scalar_one_or_none()
        if not inv:
            raise ValueError('该加工方未收到本项目的询价邀请，请先发送询价')

        # 复用已取消工单或创建新工单
        order = await InquiryService._reuse_or_create_order(
            db,
            request_id=inquiry.id,
            project_id=project_id,
            supplier_id=supplier_id,
            user_id=user_id,
            quotation_id=None,
            unit_price=unit_price,
        )
        # 从项目继承委外类型
        if project_id:
            proj = (await db.execute(
                select(EntrustProject).where(EntrustProject.id == project_id)
            )).scalar_one_or_none()
            if proj and proj.outsource_type:
                order.outsource_type = proj.outsource_type
        db.add(order)
        inquiry.status = 'awarded'
        inquiry.closed_at = datetime.now()
        await db.flush()

        from module_entrust.service.chat_notify_service import ChatNotifyService
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=user_id,
            actor_side='our',
            content=f'【系统】您有新的委外工单待接单：{order.order_no}',
            event='order_pending_accept',
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(order)
        return OutsourceOrderResponse.model_validate(order)

    # 本地优先排序参考地区
    LOCAL_PROVINCE = '山东'
    LOCAL_CITY = '青岛'

    @staticmethod
    async def _query_project_drawings(db: AsyncSession, project_id: int) -> list[DrawingBrief]:
        """查询项目所有可用的拆图，返回 DrawingBrief 列表"""
        from module_entrust.entity.do.entrust_do import EntrustMold
        from module_entrust.service.drawing_service import latest_drawing_order, normalize_mold_code

        # 查项目的模具号
        molds = (await db.execute(
            select(EntrustMold).where(EntrustMold.project_id == project_id)
        )).scalars().all()
        mold_codes = list({normalize_mold_code(m.name or '') for m in molds if m.name})

        if not mold_codes:
            return []

        # 查所有可用图纸
        drawings = (await db.execute(
            select(EntrustDrawing).where(
                EntrustDrawing.mold_code.in_(mold_codes),
                EntrustDrawing.status == 'available',
            ).order_by(EntrustDrawing.mold_code, EntrustDrawing.part_code, *latest_drawing_order())
        )).scalars().all()

        return [
            DrawingBrief(
                id=d.id,
                mold_code=d.mold_code,
                part_code=d.part_code,
                file_name=d.file_name,
                file_size_kb=d.file_size_kb,
                download_url=f'/entrust/drawing/download/{d.id}',
                file_3d=d.file_3d,
            )
            for d in drawings
        ]

    @staticmethod
    def _location_rank(province: str, city: str) -> int:
        if city == InquiryService.LOCAL_CITY and province == InquiryService.LOCAL_PROVINCE:
            return 0
        if province == InquiryService.LOCAL_PROVINCE:
            return 1
        return 2

    @staticmethod
    async def get_grouped_list(db: AsyncSession, page_num: int = 1, page_size: int = 10):
        """按项目分组查询询价汇总"""
        # 查询所有有询价单的项目
        project_ids_stmt = (
            select(EntrustOutsourceRequest.project_id, func.count(EntrustOutsourceRequest.id))
            .group_by(EntrustOutsourceRequest.project_id)
            .order_by(EntrustOutsourceRequest.project_id.desc())
        )
        project_rows = (await db.execute(project_ids_stmt)).all()

        total = len(project_rows)
        offset = (page_num - 1) * page_size
        paged = project_rows[offset:offset + page_size]

        results = []
        for project_id, inquiry_count in paged:
            # 获取项目信息
            proj_stmt = select(EntrustProject).where(EntrustProject.id == project_id)
            project = (await db.execute(proj_stmt)).scalar_one_or_none()
            if not project:
                continue

            # 获取该项目所有询价单
            req_stmt = select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.project_id == project_id)
            requests = (await db.execute(req_stmt)).scalars().all()

            latest_at = None
            for r in requests:
                if r.created_at and (not latest_at or r.created_at > latest_at):
                    latest_at = r.created_at

            # 获取所有邀请（含供应商和报价）
            req_ids = [r.id for r in requests]
            all_suppliers = []

            if req_ids:
                inv_stmt = (
                    select(EntrustInvitation, EntrustSupplier)
                    .join(EntrustSupplier, EntrustInvitation.supplier_id == EntrustSupplier.id)
                    .where(EntrustInvitation.request_id.in_(req_ids))
                )
                inv_rows = (await db.execute(inv_stmt)).all()

                # 按 supplier_id 去重，取最新的一条
                supplier_map = {}
                for inv, supplier in inv_rows:
                    sid = supplier.id
                    if sid not in supplier_map:
                        supplier_map[sid] = (inv, supplier)
                    else:
                        # 保留最新的邀请（sent_at 更大的）
                        prev_inv, _ = supplier_map[sid]
                        if inv.sent_at and prev_inv.sent_at and inv.sent_at > prev_inv.sent_at:
                            supplier_map[sid] = (inv, supplier)

                quoted_count = 0
                req_delivery_map = {r.id: r.delivery_date for r in requests}
                effective_supplier_ids = await InquiryService._effective_order_supplier_ids(db, project_id)

                for sid, (inv, supplier) in supplier_map.items():
                    snapshots = await InquiryService._collect_supplier_quote_snapshots(
                        db, project_id, sid, req_ids,
                    )
                    latest = snapshots[0] if snapshots else None
                    history_briefs = [
                        QuoteHistoryBrief(**item) for item in snapshots[1:]
                    ] if len(snapshots) > 1 else []

                    if latest and latest.get('unit_price') is not None:
                        quoted_count += 1

                    req_id = inv.request_id
                    has_effective = sid in effective_supplier_ids
                    all_suppliers.append({
                        'supplier_id': sid,
                        'supplier_name': supplier.name,
                        'province': supplier.province,
                        'city': supplier.city,
                        'invitation_id': inv.id,
                        'invitation_status': inv.status,
                        'request_id': (latest.get('request_id') if latest else None) or req_id,
                        'quotation_id': latest.get('quotation_id') if latest else None,
                        'unit_price': latest.get('unit_price') if latest else None,
                        'lead_time_days': latest.get('lead_time_days') if latest else None,
                        'delivery_date': req_delivery_map.get(req_id),
                        'quote_delivery_date': latest.get('delivery_date') if latest else None,
                        'lines_json': latest.get('lines_json') if latest else inv.draft_quote_json,
                        'note': latest.get('note') if latest else None,
                        'quoted_at': latest.get('quoted_at') if latest else None,
                        'sent_at': inv.sent_at,
                        'has_effective_order': has_effective,
                        'award_blocked_reason': (
                            InquiryService.AWARD_BLOCKED_EFFECTIVE_ORDER if has_effective else None
                        ),
                        'quote_history': history_briefs,
                    })

                # 排序：有报价的排前面 → 本地优先 → 价格升序
                all_suppliers.sort(key=lambda x: (
                    0 if x['unit_price'] is not None else 1,
                    InquiryService._location_rank(x.get('province', ''), x.get('city', '')),
                    x['unit_price'] if x['unit_price'] is not None else 999999,
                ))

                # 添加排名
                rank = 0
                for s in all_suppliers:
                    if s['unit_price'] is not None:
                        rank += 1
                        s['rank'] = rank
                        s['rank_description'] = ''  # 先空着，后续算法填充
                    else:
                        s['rank'] = None
                        s['rank_description'] = ''

            supplier_quotes = [GroupedSupplierQuote(**s) for s in all_suppliers]

            # 询价单摘要列表（用于导出）
            inquiry_briefs = [GroupedInquiryBrief.model_validate(r) for r in requests]

            has_order = bool(await InquiryService._effective_order_supplier_ids(db, project_id))

            # 查询项目图纸
            project_drawings = await InquiryService._query_project_drawings(db, project_id)

            # 查询项目模具号
            from module_entrust.service.project_service import ProjectService
            project_summary = await ProjectService._project_summary(db, project_id)

            results.append(InquiryGroupedResponse(
                project_id=project_id,
                project_name=project.name,
                project_no=project.project_no,
                inquiry_count=inquiry_count,
                latest_inquiry_at=latest_at,
                quoted_supplier_count=quoted_count if all_suppliers else 0,
                total_supplier_count=len(all_suppliers),
                suppliers=supplier_quotes,
                inquiries=inquiry_briefs,
                has_order=has_order,
                project_drawings=project_drawings,
                outsource_type=project.outsource_type,
                mold_nos=project_summary.get('mold_nos'),
            ))

        return results, total

    @staticmethod
    async def get_order_list(
        db: AsyncSession,
        page_num: int = 1,
        page_size: int = 10,
        status: str = None,
        stage: str = None,
        project_no: str | None = None,
        order_no: str | None = None,
    ):
        """查询委外工单列表（含供应商名称、项目名称等）"""
        stmt = select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id > 0)
        if status:
            stmt = stmt.where(EntrustOutsourceOrder.status == status)
        if stage:
            stmt = stmt.where(EntrustOutsourceOrder.stage == stage)
        if order_no and order_no.strip():
            stmt = stmt.where(EntrustOutsourceOrder.order_no.ilike(f'%{order_no.strip()}%'))
        if project_no and project_no.strip():
            project_ids = (
                await db.scalars(
                    select(EntrustProject.id).where(
                        EntrustProject.project_no.ilike(f'%{project_no.strip()}%')
                    )
                )
            ).all()
            if project_ids:
                stmt = stmt.where(EntrustOutsourceOrder.project_id.in_(list(project_ids)))
            else:
                stmt = stmt.where(EntrustOutsourceOrder.id == -1)
        # 总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()
        # 分页
        offset = (page_num - 1) * page_size
        stmt = stmt.order_by(EntrustOutsourceOrder.created_at.desc()).offset(offset).limit(page_size)
        orders = (await db.execute(stmt)).scalars().all()

        results = []
        for order in orders:
            item = OutsourceOrderResponse.model_validate(order).model_dump()
            # 补充供应商名称及联系信息
            if order.supplier_id:
                sup = (await db.execute(select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id))).scalar_one_or_none()
                item['supplier_name'] = sup.name if sup else ''
                if sup:
                    item['supplier_contact'] = sup.contact_name or ''
                    item['supplier_phone'] = sup.contact_phone or ''
                    addr_parts = [sup.province, sup.city, sup.district, sup.address]
                    item['supplier_address'] = ''.join(a for a in addr_parts if a) or ''
            # 补充项目名称
            if order.project_id:
                proj = (await db.execute(select(EntrustProject).where(EntrustProject.id == order.project_id))).scalar_one_or_none()
                item['project_name'] = proj.name if proj else ''
                item['project_no'] = proj.project_no if proj else ''
                item['outsource_type'] = proj.outsource_type if proj else None
            # 补充询价单信息（scope_json, delivery_date, material_preparation 等）
            if order.request_id:
                req = (await db.execute(select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id))).scalar_one_or_none()
                if req:
                    item['scope_json'] = req.scope_json
                    mold_no, part_no, part_name, scope_items = InquiryService._scope_fields_from_json(req.scope_json)
                    if mold_no:
                        item['mold_no'] = mold_no
                    if part_no:
                        item['part_no'] = part_no
                    if part_name:
                        item['part_name'] = part_name
                    if scope_items:
                        item['scope_items'] = scope_items
                    item['delivery_date'] = req.delivery_date.isoformat() if req.delivery_date else None
                    item['material_preparation'] = req.material_preparation
                    item['customer_name'] = req.customer_name
                    item['order_no_ext'] = req.order_no
                    item['deadline'] = req.deadline.isoformat() if req.deadline else None
            # 补充报价明细
            if order.quotation_id:
                quote = (await db.execute(select(EntrustQuotation).where(EntrustQuotation.id == order.quotation_id))).scalar_one_or_none()
                if quote:
                    item['lines_json'] = quote.lines_json
                    item['quote_note'] = quote.note
            results.append(item)
        return results, total

    @staticmethod
    async def accept_order(db: AsyncSession, order_id: int, supplier_user_id: int):
        """加工商确认接单"""
        # 根据 user_id 找到加工方
        supplier = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
        if not supplier:
            raise ValueError('当前账号未关联加工方信息')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')
        if order.supplier_id != supplier.id:
            raise ValueError('无权操作此工单')
        if order.status != ORDER_STATUS_OPEN or order.stage != 'pending_accept':
            raise ValueError('工单状态不允许接单')

        material_preparation = 'our_side'
        if order.request_id:
            req = (await db.execute(
                select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
            )).scalar_one_or_none()
            if req:
                material_preparation = req.material_preparation or 'our_side'

        order.stage = 'accepted'
        order.updated_at = datetime.now()
        await OrderFulfillmentService.on_order_accepted(db, order, material_preparation)
        # 接单后初始化生产进度记录
        from module_entrust.service.production_service import ProductionService
        await ProductionService.init_progress_for_order(db, order_id)
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='accept', target_type='order',
            detail=f'加工商[{supplier.name}]确认接单', operator_id=supplier_user_id,
            change_before='pending_accept', change_after='accepted',
        )
        # 导出原料收货信息 JSON
        from module_entrust.service.order_json_export import generate_order_receiving_json
        await generate_order_receiving_json(db, order)

        from module_entrust.service.chat_notify_service import ChatNotifyService
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=supplier_user_id,
            actor_side='supplier',
            content=f'【系统】加工方已确认接单，工单 {order.order_no}',
            event='order_accepted',
        )
        try:
            from module_entrust.service.todo_service import SupplierTodoService

            await SupplierTodoService.complete_order_accept_on_action(
                db,
                order_id=order_id,
                supplier_id=int(supplier.id),
                accepted=True,
            )
        except Exception as e:
            logger.warning(f'[todo] 接单待办自动完成失败: {e}')
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(order)
        return OutsourceOrderResponse.model_validate(order)

    @staticmethod
    async def reject_order(db: AsyncSession, order_id: int, supplier_user_id: int, reason: str = ''):
        """加工商拒绝接单"""
        # 根据 user_id 找到加工方
        supplier = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
        if not supplier:
            raise ValueError('当前账号未关联加工方信息')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')
        if order.supplier_id != supplier.id:
            raise ValueError('无权操作此工单')
        if order.status != ORDER_STATUS_OPEN or order.stage != 'pending_accept':
            raise ValueError('工单状态不允许拒绝')

        order.status = ORDER_STATUS_REJECTED
        order.stage = 'pending_accept'
        order.remark = (order.remark or '') + f'\n[加工商拒绝] {reason}'.strip()
        order.updated_at = datetime.now()

        # 将询价单状态恢复为 sent，允许重新选标
        if order.request_id:
            inquiry = (await db.execute(
                select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
            )).scalar_one_or_none()
            if inquiry:
                inquiry.status = 'sent'
                inquiry.winning_quote_id = None

        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='reject', target_type='order',
            detail=f'加工商[{supplier.name}]拒绝接单，原因：{reason}', operator_id=supplier_user_id,
            change_before='pending_accept', change_after='rejected',
        )

        from module_entrust.service.chat_notify_service import ChatNotifyService
        reason_text = reason or '未填写'
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=supplier_user_id,
            actor_side='supplier',
            content=f'【系统】加工方拒绝接单，工单 {order.order_no}，原因：{reason_text}',
            event='order_rejected',
        )
        try:
            from module_entrust.service.todo_service import SupplierTodoService

            await SupplierTodoService.complete_order_accept_on_action(
                db,
                order_id=order_id,
                supplier_id=int(supplier.id),
                accepted=False,
                reason=reason,
            )
        except Exception as e:
            logger.warning(f'[todo] 拒单待办自动完成失败: {e}')
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(order)
        return OutsourceOrderResponse.model_validate(order)

    @staticmethod
    async def get_supplier_orders(db: AsyncSession, supplier_user_id: int):
        """加工商查看自己的工单列表"""
        supplier = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
        if not supplier:
            return []

        orders = (await db.execute(
            select(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.supplier_id == supplier.id,
                EntrustOutsourceOrder.status.in_(
                    (*ACTIVE_ORDER_STATUSES, ORDER_STATUS_REJECTED, 'closed')
                ),
            ).order_by(EntrustOutsourceOrder.created_at.desc())
        )).scalars().all()

        results = []
        for order in orders:
            item = OutsourceOrderResponse.model_validate(order).model_dump()
            # 补充供应商联系信息（自己的）
            item['supplier_name'] = supplier.name
            item['supplier_contact'] = supplier.contact_name or ''
            item['supplier_phone'] = supplier.contact_phone or ''
            addr_parts = [supplier.province, supplier.city, supplier.district, supplier.address]
            item['supplier_address'] = ''.join(a for a in addr_parts if a) or ''
            # 补充项目信息
            if order.project_id:
                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == order.project_id)
                )).scalar_one_or_none()
                item['project_name'] = proj.name if proj else ''
                item['project_no'] = proj.project_no if proj else ''
                item['outsource_type'] = proj.outsource_type if proj else None
            # 补充询价单信息
            if order.request_id:
                req = (await db.execute(
                    select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
                )).scalar_one_or_none()
                if req:
                    item['scope_json'] = req.scope_json
                    item['delivery_date'] = req.delivery_date.isoformat() if req.delivery_date else None
                    item['material_preparation'] = req.material_preparation
                    item['title'] = req.title
            # 补充报价明细
            if order.quotation_id:
                quote = (await db.execute(
                    select(EntrustQuotation).where(EntrustQuotation.id == order.quotation_id)
                )).scalar_one_or_none()
                if quote:
                    item['lines_json'] = quote.lines_json
            from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
            if item.get('material_preparation') != 'supplier':
                item['material_supply_status'] = await OrderFulfillmentService.calc_material_supply_ship_status(
                    db, order.id,
                )
            else:
                item['material_supply_status'] = 'not_required'
            results.append(item)
        return results
