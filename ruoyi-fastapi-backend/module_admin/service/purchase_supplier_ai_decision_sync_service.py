from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.do.purchase_supplier_ai_conversation_do import PurchaseSupplierAiConversationIndex
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiDecisionSyncResultModel,
    ProcurementAiStatusCallbackModel,
    PurchaseSupplierAiConversationModel,
)
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.log_util import logger


class PurchaseSupplierAiDecisionSyncService:
    """Sync supplier AI direct-order accept/reject callbacks into ERP purchase decisions."""

    @classmethod
    def _conversation_service(cls, conversation_service):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @classmethod
    async def sync_decision_order_from_callback_services(
        cls,
        db: AsyncSession,
        payload: ProcurementAiStatusCallbackModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> ProcurementAiDecisionSyncResultModel:
        service = cls._conversation_service(conversation_service)
        status = service._normalize_external_status(payload.status or payload.event_type)
        external_order = {
            'id': payload.order_id or payload.external_order_id,
            'orderId': payload.order_id,
            'externalOrderId': payload.external_order_id,
            'external_inquiry_id': payload.external_inquiry_id,
            'externalInquiryId': payload.external_inquiry_id,
            'request_key': payload.request_key,
            'requestKey': payload.request_key,
            'supplier_code': payload.supplier_code,
            'supplierCode': payload.supplier_code,
            'supplier_name': payload.supplier_name,
            'supplierName': payload.supplier_name,
            'status': status,
            'delivery_due_at': payload.delivery_due_at,
            'deliveryDueAt': payload.delivery_due_at,
            'totalAmount': payload.total_amount,
            'latest_quote': payload.latest_quote,
            'latestQuote': payload.latest_quote,
            'items': payload.items,
            'payload': payload.payload,
        }
        return await service._sync_decision_order_from_external_payload(
            db,
            external_order,
            operator_id=operator_id,
            operator_name=operator_name,
        )

    @classmethod
    async def sync_pending_decision_ai_orders_services(
        cls,
        db: AsyncSession,
        *,
        limit: int = 200,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> list[ProcurementAiDecisionSyncResultModel]:
        service = cls._conversation_service(conversation_service)
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(
                PurchaseSupplierAiConversationIndex.biz_stage.in_(['decision', 'direct_order']),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
                PurchaseSupplierAiConversationIndex.supplier_visible == 1,
                or_(
                    PurchaseSupplierAiConversationIndex.status.is_(None),
                    PurchaseSupplierAiConversationIndex.status.notin_(
                        ['order_created', 'buyer_rejected', 'not_awarded', 'order_finished', 'order_cancelled']
                    ),
                ),
            )
            .order_by(PurchaseSupplierAiConversationIndex.updated_at.desc())
            .limit(int(limit or 200))
        )
        sync_results: list[ProcurementAiDecisionSyncResultModel] = []
        for row in result.scalars().all():
            if not row.supplier_code or not row.external_inquiry_id:
                continue
            try:
                external_rows = await ProcurementAiAdapter.list_orders(
                    supplier_code=row.supplier_code,
                    external_inquiry_id=row.external_inquiry_id,
                )
                model = service._index_to_model(row)
                for external_order in external_rows:
                    session_id = str(service._value(external_order, 'session_id', 'sessionId') or '')
                    order_id = str(service._value(external_order, 'id') or '')
                    if session_id != str(row.external_session_id) and (
                        not row.external_order_id or order_id != str(row.external_order_id)
                    ):
                        continue
                    sync_result = await service._sync_decision_order_from_external_payload(
                        db,
                        external_order,
                        fallback_model=model,
                        operator_id=operator_id,
                        operator_name=operator_name,
                    )
                    if sync_result.group_id is not None:
                        sync_results.append(sync_result)
                    break
            except Exception as exc:
                logger.warning(
                    '采购 AI 决策状态兜底同步失败: session={} error={}',
                    row.external_session_id,
                    exc,
                )
        return sync_results

    @classmethod
    async def _sync_decision_order_after_supplier_confirm(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        conversation: PurchaseSupplierAiConversationModel,
        operator_id: int | None,
        operator_name: str | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        stage = str(conversation.biz_stage or '').strip()
        if stage not in {'decision', 'direct_order'}:
            return conversation

        status = service._normalize_external_status(
            service._value(external_order, 'status', 'eventType', 'event_type') or conversation.status
        )
        if status not in {'order_accepted', 'order_rejected'}:
            return conversation

        sync_payload = dict(external_order or {})
        sync_payload.setdefault('status', status)
        if conversation.external_order_id:
            sync_payload.setdefault('id', conversation.external_order_id)
            sync_payload.setdefault('orderId', conversation.external_order_id)
            sync_payload.setdefault('externalOrderId', conversation.external_order_id)
        if conversation.external_inquiry_id or conversation.group_no:
            group_no = conversation.external_inquiry_id or conversation.group_no
            sync_payload.setdefault('external_inquiry_id', group_no)
            sync_payload.setdefault('externalInquiryId', group_no)
        if conversation.request_key:
            sync_payload.setdefault('request_key', conversation.request_key)
            sync_payload.setdefault('requestKey', conversation.request_key)
        if conversation.supplier_code:
            sync_payload.setdefault('supplier_code', conversation.supplier_code)
            sync_payload.setdefault('supplierCode', conversation.supplier_code)
        if conversation.supplier_name:
            sync_payload.setdefault('supplier_name', conversation.supplier_name)
            sync_payload.setdefault('supplierName', conversation.supplier_name)

        try:
            sync_result = await service._sync_decision_order_from_external_payload(
                db,
                sync_payload,
                fallback_model=conversation,
                operator_id=operator_id,
                operator_name=operator_name,
            )
            logger.info(
                'Purchase AI supplier confirm sync completed: group={} supplier={} external_order={} status={} synced={} order={}',
                sync_result.group_no or conversation.group_no,
                conversation.supplier_code,
                conversation.external_order_id,
                sync_result.external_status,
                sync_result.synced,
                sync_result.order_no,
            )
        except Exception as exc:
            logger.warning(
                'Purchase AI supplier confirm sync failed: group={} supplier={} external_order={} status={} error={}',
                conversation.group_no or conversation.external_inquiry_id,
                conversation.supplier_code,
                conversation.external_order_id,
                status,
                exc,
            )
            if conversation.external_session_id:
                await service._mark_system_preview(
                    db,
                    conversation.external_session_id,
                    preview='供应商已通过 AI 会话确认接单，本地采购决策自动同步失败，请在采购决策页手动确认或检查日志',
                    unread_target='buyer',
                )
            return conversation

        row = await service._get_index_by_session(db, conversation.external_session_id or '')
        if row is None:
            return conversation
        return service._index_to_model(row, fallback=conversation)

    @classmethod
    def _normalize_external_status(cls, value: Any) -> str:
        status = str(value or '').strip()
        event_map = {
            'order_accepted': 'order_accepted',
            'order_rejected': 'order_rejected',
            'procurement.order_accepted': 'order_accepted',
            'procurement.order_rejected': 'order_rejected',
        }
        return event_map.get(status, status)

    @classmethod
    def _external_order_id(
        cls, external_order: dict[str, Any], *, conversation_service=None
    ) -> str | None:
        service = cls._conversation_service(conversation_service)
        value = service._value(external_order, 'id', 'orderId', 'order_id', 'externalOrderId', 'external_order_id')
        return str(value) if value else None

    @classmethod
    def _external_group_no(
        cls,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
        *,
        conversation_service=None,
    ) -> str | None:
        service = cls._conversation_service(conversation_service)
        group_no = (
            service._value(external_order, 'external_inquiry_id', 'externalInquiryId')
            or (fallback_model.external_inquiry_id if fallback_model else None)
            or (fallback_model.group_no if fallback_model else None)
        )
        if group_no:
            return str(group_no)
        request_key = str(service._value(external_order, 'request_key', 'requestKey') or '')
        match = re.search(r'(PG\d+)', request_key)
        return match.group(1) if match else None

    @classmethod
    async def _get_partner_by_code(cls, db: AsyncSession, supplier_code: str | None) -> Partner | None:
        if not supplier_code:
            return None
        result = await db.execute(
            select(Partner).where(
                Partner.partner_code == str(supplier_code),
                Partner.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def _get_group_by_no(cls, db: AsyncSession, group_no: str | None) -> PurchaseRequestSplitGroup | None:
        if not group_no:
            return None
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.group_no == str(group_no),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .order_by(PurchaseRequestSplitGroup.created_at.desc(), PurchaseRequestSplitGroup.id.desc())
        )
        return result.scalars().first()

    @classmethod
    async def _external_total_amount(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier_id: int,
        conversation_service=None,
    ) -> float:
        service = cls._conversation_service(conversation_service)
        latest_quote = service._value(external_order, 'latest_quote', 'latestQuote')
        latest_quote = latest_quote if isinstance(latest_quote, dict) else {}
        candidates = [
            service._value(external_order, 'totalAmount', 'total_amount'),
            latest_quote.get('totalAmount'),
            latest_quote.get('total_amount'),
        ]
        for value in candidates:
            amount = service._number(value, default=0)
            if amount > 0:
                return amount

        items = service._value(external_order, 'items') or []
        if isinstance(items, list):
            total = 0.0
            for item in items:
                if not isinstance(item, dict):
                    continue
                line_total = service._number(item.get('totalAmount') or item.get('total_amount') or item.get('amount'), default=0)
                if line_total <= 0:
                    line_total = service._number(item.get('unitPrice') or item.get('unit_price'), default=0) * service._number(
                        item.get('quantity'),
                        default=0,
                    )
                total += line_total
            if total > 0:
                return round(total, 2)

        details = await PurchaseRequestSplitGroupDao.list_group_details(db, int(group.id))
        pricing_payload = await PurchaseDecisionService._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        fallback_total = pricing_payload.get('group_total_amount') if isinstance(pricing_payload, dict) else None
        amount = service._number(
            fallback_total
            if fallback_total is not None
            else getattr(group, 'final_confirmed_price', None) or getattr(group, 'total_amount', None),
            default=0,
        )
        return round(amount, 2)

    @classmethod
    async def _sync_decision_rejected(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier: Partner,
        index_row: PurchaseSupplierAiConversationIndex | None,
        operator_id: int | None,
        conversation_service=None,
    ) -> ProcurementAiDecisionSyncResultModel:
        service = cls._conversation_service(conversation_service)
        previous_status = str(getattr(group, 'group_status', None) or '')
        if previous_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            logger.warning(
                '采购 AI 拒单回调晚于本地采购订单生成，忽略回退: group={} supplier={}',
                getattr(group, 'group_no', None),
                getattr(supplier, 'partner_code', None),
            )
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id) if group.order_id else None,
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_rejected',
                message='local order already created; reject callback ignored',
            )

        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=True,
            abnormal_reason='supplier_rejected',
            abnormal_note='AI supplier rejected direct order',
            frozen_flag=False,
        )
        await PurchaseRequestSplitGroupDao.update_group(
            db,
            int(group.id),
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'frozen_flag': flow_fields['frozen_flag'],
                'transfer_from_supplier_id': int(supplier.id),
                'transfer_from_supplier_name': supplier.partner_name,
                'transfer_reason': 'AI supplier rejected direct order',
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.execute(
            update(PurchaseRequestGroupSupplierCandidate)
            .where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(group.id),
                PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier.id),
            )
            .values(status='rejected', updated_by=operator_id, updated_at=datetime.now())
        )
        await service._update_decision_sync_index(
            db,
            row=index_row,
            external_order=external_order,
            status='order_rejected',
            group=group,
            supplier=supplier,
            order_id=None,
            order_no=None,
            preview='供应商已通过 AI 会话拒绝接单',
        )
        await db.commit()
        return ProcurementAiDecisionSyncResultModel(
            group_id=int(group.id),
            group_no=group.group_no,
            previous_status=previous_status,
            current_status=PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            synced=previous_status != PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            external_status='order_rejected',
            message='supplier rejected; group requires reconfirm',
        )

    @classmethod
    async def _sync_decision_accepted(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier: Partner,
        index_row: PurchaseSupplierAiConversationIndex | None,
        operator_id: int | None,
        operator_name: str | None,
        conversation_service=None,
    ) -> ProcurementAiDecisionSyncResultModel:
        service = cls._conversation_service(conversation_service)
        previous_status = str(getattr(group, 'group_status', None) or '')
        selected_supplier_id = int(getattr(group, 'supplier_id', 0) or 0)
        if (
            previous_status in {
                PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
                PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
            }
            and selected_supplier_id
            and selected_supplier_id != int(supplier.id)
        ):
            logger.warning(
                '采购 AI 接单供应商与本地已确认供应商不一致，忽略自动下单: group={} accepted_supplier={} selected_supplier={}',
                getattr(group, 'group_no', None),
                getattr(supplier, 'partner_code', None),
                selected_supplier_id,
            )
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id) if group.order_id else None,
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_accepted',
                message='accepted supplier does not match selected local supplier',
            )
        if previous_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
            await service._update_decision_sync_index(
                db,
                row=index_row,
                external_order=external_order,
                status='order_accepted',
                group=group,
                supplier=supplier,
                order_id=int(group.order_id),
                order_no=group.order_no,
                preview='供应商已通过 AI 会话确认接单',
            )
            await db.commit()
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id),
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_accepted',
                message='local order already created',
            )

        sync_operator_id = operator_id if operator_id is not None else service.AI_SYNC_OPERATOR_ID
        sync_operator_name = operator_name or service.AI_SYNC_OPERATOR_NAME
        total_amount = await service._external_total_amount(
            db,
            external_order=external_order,
            group=group,
            supplier_id=int(supplier.id),
        )
        if total_amount <= 0:
            raise ServiceException(message='AI接单同步失败：缺少有效最终价格，无法生成采购订单')

        delivery_date = (
            service._parse_datetime(service._value(external_order, 'delivery_due_at', 'deliveryDueAt'))
            or getattr(group, 'delivery_date', None)
            or datetime.now()
        )
        if previous_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=int(group.id),
                payload=PurchaseDecisionConfirmModel(
                    supplier_id=int(supplier.id),
                    delivery_date=delivery_date,
                    pricing_mode=getattr(group, 'pricing_mode', None) or 'ai_direct_order',
                    suggested_price=total_amount,
                    final_confirmed_price=total_amount,
                    pricing_remark='AI supplier accepted; auto-created purchase order',
                ),
                operator_id=sync_operator_id,
                operator_name=sync_operator_name,
            )
            group = await service._get_group(db, int(group.id))

        if getattr(group, 'group_status', None) == PurchaseStatusRegistry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
            order_id = int(group.order_id)
            order_no = group.order_no
        else:
            order_result = await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=int(group.id),
                operator_id=sync_operator_id,
                operator_name=sync_operator_name,
            )
            first_order = order_result.orders[0] if getattr(order_result, 'orders', None) else None
            order_id = int(getattr(first_order, 'order_id')) if first_order and getattr(first_order, 'order_id', None) else None
            order_no = getattr(first_order, 'order_no', None) if first_order else None
            group = await service._get_group(db, int(group.id))

        await service._update_decision_sync_index(
            db,
            row=index_row,
            external_order=external_order,
            status='order_accepted',
            group=group,
            supplier=supplier,
            order_id=order_id,
            order_no=order_no,
            preview='供应商已通过 AI 会话确认接单，采购订单已自动生成',
        )
        await service._mark_other_group_conversations_not_awarded(
            db,
            group_id=int(group.id),
            selected_supplier_id=int(supplier.id),
        )
        await db.commit()
        return ProcurementAiDecisionSyncResultModel(
            group_id=int(group.id),
            group_no=group.group_no,
            order_id=order_id,
            order_no=order_no,
            previous_status=previous_status,
            current_status=str(getattr(group, 'group_status', None) or ''),
            synced=previous_status != str(getattr(group, 'group_status', None) or ''),
            external_status='order_accepted',
            message='supplier accepted; local purchase order created',
        )

    @classmethod
    async def _sync_decision_order_from_external_payload(
        cls,
        db: AsyncSession,
        external_order: dict[str, Any],
        *,
        fallback_model: PurchaseSupplierAiConversationModel | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> ProcurementAiDecisionSyncResultModel:
        service = cls._conversation_service(conversation_service)
        status = service._normalize_external_status(service._value(external_order, 'status', 'eventType', 'event_type'))
        if status not in {'order_accepted', 'order_rejected'}:
            return ProcurementAiDecisionSyncResultModel(
                external_status=status,
                synced=False,
                message='external status does not require local decision sync',
            )

        group = await service._get_group(db, int(fallback_model.group_id)) if fallback_model and fallback_model.group_id else None
        group_no = service._external_group_no(external_order, fallback_model)
        if group is None:
            group = await service._get_group_by_no(db, group_no)
        if group is None:
            return ProcurementAiDecisionSyncResultModel(
                group_no=group_no,
                external_status=status,
                synced=False,
                message='local split group not found',
            )

        supplier = await service._get_partner(db, int(fallback_model.supplier_id)) if fallback_model and fallback_model.supplier_id else None
        supplier_code = (
            service._value(external_order, 'supplier_code', 'supplierCode')
            or (fallback_model.supplier_code if fallback_model else None)
        )
        if supplier is None:
            supplier = await service._get_partner_by_code(db, supplier_code)
        if supplier is None:
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                external_status=status,
                synced=False,
                message='local supplier not found',
            )

        index_row = await service._get_index_for_decision_sync(
            db,
            external_order=external_order,
            fallback_model=fallback_model,
            group_id=int(group.id),
            supplier_id=int(supplier.id),
        )
        if status == 'order_rejected':
            return await service._sync_decision_rejected(
                db,
                external_order=external_order,
                group=group,
                supplier=supplier,
                index_row=index_row,
                operator_id=operator_id,
            )
        return await service._sync_decision_accepted(
            db,
            external_order=external_order,
            group=group,
            supplier=supplier,
            index_row=index_row,
            operator_id=operator_id,
            operator_name=operator_name,
        )
