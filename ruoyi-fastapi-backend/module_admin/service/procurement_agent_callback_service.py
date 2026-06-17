from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
from module_admin.service.production_exception_service import ProductionExceptionService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class ProcurementAgentCallbackService:
    """Handle Agent procurement AI callbacks inside ERP ownership boundaries."""

    QUOTE_EVENTS = {'quote_results_submitted', 'quote_result', 'quote_submitted'}
    ACCEPT_EVENTS = {'supplier_order_accepted', 'order_accepted', 'accepted'}
    REJECT_EVENTS = {'supplier_rejected', 'supplier_order_rejected', 'rejected'}
    TIMEOUT_EVENTS = {'supplier_reply_timeout', 'no_supplier_accepted', 'timeout'}
    FOLLOWUP_EXCEPTION_EVENTS = {'followup_exception', 'supplier_followup_exception'}

    @classmethod
    async def handle_callback(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        default_event_type: str,
    ) -> dict[str, Any]:
        event_type = cls._normalize_event_type(
            cls._value(payload, 'eventType', 'event_type', 'exceptionType', 'type') or default_event_type
        )
        idempotency_key = cls._build_idempotency_key(event_type, payload)
        existing_message = await cls._get_existing_message(db, idempotency_key)
        if existing_message:
            return {
                'eventType': event_type,
                'idempotencyKey': idempotency_key,
                'dispatchId': existing_message.dispatch_id,
                'duplicate': True,
                'updated': [],
            }

        now = datetime.now()
        partner = await cls._resolve_partner(db, payload)
        order = await cls._resolve_order(db, payload)
        group = await cls._resolve_group(db, payload, order=order)
        dispatch = await cls._resolve_dispatch(db, payload, event_type=event_type, partner=partner, order=order, group=group)
        cls._refresh_dispatch_from_callback(dispatch, payload, event_type=event_type, partner=partner, order=order, group=group, now=now)

        updates: list[str] = []
        erp_exception_id: int | None = None
        if event_type in cls.QUOTE_EVENTS:
            updates.extend(await cls._apply_quote_results(db, payload, group=group, now=now))
        elif event_type in cls.ACCEPT_EVENTS:
            updates.extend(await cls._apply_order_acceptance(db, payload, order=order, group=group, now=now))
        elif event_type in cls.REJECT_EVENTS or event_type in cls.TIMEOUT_EVENTS:
            updates.extend(await cls._apply_exception_event(db, payload, event_type=event_type, order=order, group=group, now=now))
        elif event_type in cls.FOLLOWUP_EXCEPTION_EVENTS:
            dispatch.status = 'followup_exception'
            dispatch.closed_at = now
            dispatch.closed_reason = cls._summary(payload, event_type)
            updates.append('dispatch.followup_exception')
            erp_exception_id = await cls._create_supplier_followup_exception(
                db,
                payload,
                partner=partner,
                order=order,
                group=group,
            )
            if erp_exception_id is not None:
                updates.append('production_exception.created')
        else:
            updates.append('message.recorded')

        dispatch.reply = payload
        dispatch.replied_at = dispatch.replied_at or now
        dispatch.submitted_to_erp_at = now
        dispatch.updated_at = now

        message = await cls._add_message(db, dispatch, payload, event_type=event_type, idempotency_key=idempotency_key, now=now)
        await db.flush()
        return {
            'eventType': event_type,
            'idempotencyKey': idempotency_key,
            'dispatchId': int(dispatch.id) if dispatch.id is not None else None,
            'messageId': int(message.id) if message.id is not None else None,
            'erpExceptionId': erp_exception_id,
            'duplicate': False,
            'updated': updates,
        }

    @classmethod
    async def _get_existing_message(cls, db: AsyncSession, idempotency_key: str) -> PurchaseSupplierAiMessage | None:
        result = await db.execute(
            select(PurchaseSupplierAiMessage)
            .where(PurchaseSupplierAiMessage.external_message_id == idempotency_key)
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def _resolve_dispatch(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        event_type: str,
        partner: Partner | None,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
    ) -> PurchaseSupplierAiDispatch:
        conditions = []
        external_order_id = cls._text(cls._value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId'))
        external_session_id = cls._text(cls._value(payload, 'externalSessionId', 'external_session_id', 'sessionId'))
        request_key = cls._text(cls._value(payload, 'requestKey', 'request_key'))
        if external_order_id:
            conditions.append(PurchaseSupplierAiDispatch.external_order_id == external_order_id)
        if external_session_id:
            conditions.append(PurchaseSupplierAiDispatch.external_session_id == external_session_id)
        if request_key:
            conditions.append(PurchaseSupplierAiDispatch.source_no == request_key)
        if order is not None:
            conditions.append(
                (PurchaseSupplierAiDispatch.source_type == 'purchase_order')
                & (PurchaseSupplierAiDispatch.source_id == int(order.id))
            )
        if group is not None:
            conditions.append(
                (PurchaseSupplierAiDispatch.source_type == 'split_group')
                & (PurchaseSupplierAiDispatch.source_id == int(group.id))
            )

        if conditions:
            result = await db.execute(
                select(PurchaseSupplierAiDispatch)
                .where(or_(*conditions), PurchaseSupplierAiDispatch.is_deleted == 0)
                .order_by(PurchaseSupplierAiDispatch.id.desc())
                .limit(1)
            )
            dispatch = result.scalars().first()
            if dispatch is not None:
                return dispatch

        source_type = 'callback'
        source_id = 0
        source_no = request_key or external_order_id or external_session_id
        if group is not None:
            source_type = 'split_group'
            source_id = int(group.id)
            source_no = group.group_no
        elif order is not None:
            source_type = 'purchase_order'
            source_id = int(order.id)
            source_no = order.order_no

        dispatch = PurchaseSupplierAiDispatch(
            source_type=source_type,
            source_id=source_id,
            source_no=source_no,
            supplier_id=int(partner.id) if partner is not None and partner.id is not None else 0,
            supplier_code=cls._supplier_code(payload, partner),
            supplier_name=cls._supplier_name(payload, partner),
            stage=cls._stage_for_event(event_type),
            status=cls._status_for_event(event_type),
            payload=payload,
            external_order_id=external_order_id,
            external_session_id=external_session_id,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            is_deleted=0,
        )
        db.add(dispatch)
        await db.flush()
        return dispatch

    @classmethod
    def _refresh_dispatch_from_callback(
        cls,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
        *,
        event_type: str,
        partner: Partner | None,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> None:
        dispatch.stage = cls._stage_for_event(event_type)
        dispatch.status = cls._status_for_event(event_type)
        dispatch.payload = dispatch.payload or payload
        dispatch.external_order_id = dispatch.external_order_id or cls._text(
            cls._value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')
        )
        dispatch.external_session_id = dispatch.external_session_id or cls._text(
            cls._value(payload, 'externalSessionId', 'external_session_id', 'sessionId')
        )
        dispatch.supplier_id = dispatch.supplier_id or (
            int(partner.id) if partner is not None and partner.id is not None else 0
        )
        dispatch.supplier_code = dispatch.supplier_code or cls._supplier_code(payload, partner)
        dispatch.supplier_name = dispatch.supplier_name or cls._supplier_name(payload, partner)
        if group is not None:
            dispatch.source_type = 'split_group'
            dispatch.source_id = int(group.id)
            dispatch.source_no = group.group_no
        elif order is not None and dispatch.source_type == 'callback':
            dispatch.source_type = 'purchase_order'
            dispatch.source_id = int(order.id)
            dispatch.source_no = order.order_no
        dispatch.updated_at = now

    @classmethod
    async def _add_message(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
        *,
        event_type: str,
        idempotency_key: str,
        now: datetime,
    ) -> PurchaseSupplierAiMessage:
        max_sequence = (
            await db.execute(
                select(func.max(PurchaseSupplierAiMessage.sequence_no)).where(
                    PurchaseSupplierAiMessage.dispatch_id == int(dispatch.id)
                )
            )
        ).scalar_one_or_none()
        message = PurchaseSupplierAiMessage(
            dispatch_id=int(dispatch.id),
            external_session_id=dispatch.external_session_id,
            external_message_id=idempotency_key,
            event_type=event_type,
            role='system',
            content=cls._summary(payload, event_type),
            payload=payload,
            sender_name='Agent',
            sequence_no=int(max_sequence or 0) + 1,
            occurred_at=cls._parse_datetime(cls._value(payload, 'occurredAt', 'occurred_at', 'createdAt')) or now,
            created_at=now,
        )
        db.add(message)
        return message

    @classmethod
    async def _apply_quote_results(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        updates: list[str] = []
        if group is None:
            return ['quote.recorded_without_group']

        quotes = cls._quote_list(payload)
        for quote in quotes:
            partner = await cls._resolve_partner(db, quote)
            supplier_id = cls._as_int(cls._value(quote, 'partnerId', 'supplierId', 'externalSupplierId'))
            supplier_name = cls._text(cls._value(quote, 'supplierName', 'partnerName')) or None
            if partner is not None:
                supplier_id = int(partner.id)
                supplier_name = partner.partner_name
            if not supplier_id:
                continue

            price = cls._number(cls._value(quote, 'totalPrice', 'quoteAmount', 'price', 'amount'))
            result = await db.execute(
                select(PurchaseRequestGroupSupplierCandidate).where(
                    PurchaseRequestGroupSupplierCandidate.split_group_id == int(group.id),
                    PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier_id),
                )
            )
            candidate = result.scalars().first()
            if candidate is None:
                candidate = PurchaseRequestGroupSupplierCandidate(
                    request_id=int(group.request_id),
                    split_group_id=int(group.id),
                    group_uid=group.group_uid,
                    biz_type=group.biz_type,
                    category_name=group.category_name,
                    partner_id=int(supplier_id),
                    partner_name=supplier_name,
                    rank_no=0,
                    price=price,
                    status='quoted',
                    source_type='procurement_ai',
                    metadata_json={'procurementAiQuote': quote},
                    created_at=now,
                    updated_at=now,
                )
                db.add(candidate)
            else:
                candidate.price = price if price is not None else candidate.price
                candidate.status = 'quoted'
                candidate.partner_name = supplier_name or candidate.partner_name
                candidate.metadata_json = {
                    **(candidate.metadata_json or {}),
                    'procurementAiQuote': quote,
                }
                candidate.updated_at = now
            updates.append(f'candidate.{supplier_id}.quoted')

        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
            has_order=bool(group.order_id),
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=bool(group.frozen_flag),
        )
        group.group_status = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
        group.current_stage_code = flow_fields['current_stage_code']
        group.stage_snapshot = flow_fields['stage_snapshot']
        group.abnormal_flag = flow_fields['abnormal_flag']
        group.abnormal_reason = flow_fields['abnormal_reason']
        group.abnormal_note = flow_fields['abnormal_note']
        group.pricing_mode = group.pricing_mode or 'supplier_quote'
        group.pricing_remark = cls._text(cls._value(payload, 'remark', 'message')) or group.pricing_remark
        group.updated_at = now
        updates.append('group.pending_pricing_confirm')
        return updates

    @classmethod
    async def _apply_order_acceptance(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        if order is None and group is not None and group.order_id:
            order = await cls._get_order_by_id(db, int(group.order_id))
        if order is None:
            return ['acceptance.recorded_without_order']

        order.supplier_confirm_status = PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
        order.supplier_confirm_time = cls._parse_datetime(cls._value(payload, 'acceptedAt', 'confirmedAt')) or now
        order.supplier_confirm_user_name = cls._text(cls._value(payload, 'supplierUserName', 'operatorName')) or '采购AI'
        order.supplier_confirm_remark = cls._summary(payload, 'supplier_order_accepted')[:500]
        expected_date = cls._parse_datetime(cls._value(payload, 'deliveryDate', 'expectedDate', 'deliveryDueAt'))
        if expected_date is not None:
            order.expected_date = expected_date
        order.updated_at = now
        return ['order.accepted']

    @classmethod
    async def _apply_exception_event(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        event_type: str,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        updates: list[str] = []
        if order is None and group is not None and group.order_id:
            order = await cls._get_order_by_id(db, int(group.order_id))

        if order is not None and event_type in cls.REJECT_EVENTS.union({'no_supplier_accepted'}):
            order.supplier_confirm_status = PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_REJECTED
            order.supplier_confirm_time = now
            order.supplier_confirm_user_name = cls._text(cls._value(payload, 'supplierUserName')) or '采购AI'
            order.supplier_confirm_remark = cls._summary(payload, event_type)[:500]
            order.updated_at = now
            updates.append('order.rejected')

        if group is not None:
            target_status = (
                PurchaseStatusRegistry.GROUP_STATUS_SUPPLIER_REJECTED
                if event_type in cls.REJECT_EVENTS
                else PurchaseStatusRegistry.GROUP_STATUS_PENDING_TRANSFER
            )
            flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
                group_status=target_status,
                has_order=bool(group.order_id),
                has_delivery=False,
                has_arrival=False,
                has_inbound=False,
                abnormal_flag=True,
                abnormal_reason=event_type,
                abnormal_note=cls._summary(payload, event_type),
                frozen_flag=bool(group.frozen_flag),
            )
            group.group_status = target_status
            group.current_stage_code = flow_fields['current_stage_code']
            group.stage_snapshot = flow_fields['stage_snapshot']
            group.abnormal_flag = flow_fields['abnormal_flag']
            group.abnormal_reason = flow_fields['abnormal_reason']
            group.abnormal_note = flow_fields['abnormal_note']
            group.updated_at = now
            updates.append(f'group.{target_status}')

        return updates or ['exception.recorded_without_source']

    @classmethod
    async def _create_supplier_followup_exception(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        partner: Partner | None,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
    ) -> int | None:
        exception_payload = payload.get('exception') if isinstance(payload.get('exception'), dict) else {}

        def pick(*keys: str) -> Any:
            for source in (payload, exception_payload):
                value = cls._value(source, *keys)
                if value not in (None, ''):
                    return value
            return None

        exception_type = cls._text(pick('exceptionType', 'exception_type', 'type')) or 'purchase_delay'
        description = (
            cls._text(pick('description', 'remark', 'reason', 'message'))
            or cls._summary(payload, 'supplier_followup_exception')
        )
        order_no = (
            cls._text(
                pick(
                    'orderNo',
                    'order_no',
                    'purchaseOrderNo',
                    'purchase_order_no',
                    'relatedDocNo',
                    'related_doc_no',
                )
            )
            or (order.order_no if order is not None else None)
            or (group.order_no if group is not None else None)
        )
        part_no = cls._text(
            pick('partNo', 'part_no', 'affectedMaterialNo', 'affected_material_no', 'materialNo', 'material_no')
        )
        supplier_name = cls._supplier_name(payload, partner)
        affected_resource = cls._text(pick('affectedResource', 'affected_resource'))
        if not affected_resource:
            material_name = cls._text(
                pick('affectedMaterial', 'affected_material', 'partName', 'part_name', 'materialName', 'material_name')
            )
            affected_resource = ' / '.join(item for item in (supplier_name, material_name or part_no) if item) or None

        result = await ProductionExceptionService.add_production_exception_services(
            db,
            ProductionExceptionSaveModel(
                type=exception_type,
                level=cls._normalize_exception_level(pick('level', 'severity', 'riskLevel', 'risk_level')),
                project_no=cls._text(pick('projectNo', 'project_no')),
                mold_no=cls._text(pick('moldNo', 'mold_no')),
                part_no=part_no,
                affected_resource=affected_resource,
                description=description,
                est_hours=cls._number(pick('estHours', 'est_hours', 'estimatedHours', 'estimated_hours')),
                handle_type='manual_followup',
                source_type='purchase',
                source_module='procurement_ai',
                related_doc_type='purchase_order',
                related_doc_no=order_no,
                related_doc_id=int(order.id) if order is not None and order.id is not None else None,
                related_doc_line_id=cls._as_int(
                    pick('purchaseOrderDetailId', 'purchase_order_detail_id', 'orderDetailId', 'order_detail_id')
                ),
                affected_qty=cls._number(pick('affectedQty', 'affected_qty', 'quantity', 'qty')),
                unit=cls._text(pick('unit', 'uom')),
                object_type='supplier_order',
                object_no=supplier_name or cls._supplier_code(payload, partner),
                owner_dept=cls._text(pick('ownerDept', 'owner_dept')) or '采购',
                owner_user=cls._text(pick('ownerUser', 'owner_user', 'supplierName', 'supplier_name')),
                sub_status='采购处理',
                attachments=cls._json_dumps(pick('attachments', 'files')),
            ),
            auto_commit=False,
        )
        return cls._as_int(result.get('id')) if isinstance(result, dict) else None

    @classmethod
    async def _resolve_partner(cls, db: AsyncSession, payload: dict[str, Any]) -> Partner | None:
        partner_id = cls._as_int(cls._value(payload, 'partnerId', 'supplierId', 'externalSupplierId'))
        supplier_code = cls._text(cls._value(payload, 'supplierCode', 'supplier_code', 'partnerCode'))
        conditions = []
        if partner_id:
            conditions.append(Partner.id == partner_id)
        if supplier_code:
            conditions.append(Partner.partner_code == supplier_code)
        if not conditions:
            return None
        result = await db.execute(select(Partner).where(or_(*conditions), Partner.is_deleted == 0).limit(1))
        return result.scalars().first()

    @classmethod
    async def _resolve_order(cls, db: AsyncSession, payload: dict[str, Any]) -> PurchaseOrder | None:
        order_id = cls._as_int(cls._value(payload, 'orderId', 'purchaseOrderId', 'sourceId'))
        if order_id:
            order = await cls._get_order_by_id(db, order_id)
            if order is not None:
                return order

        source_nos = cls._source_no_candidates(payload)
        if not source_nos:
            return None
        result = await db.execute(
            select(PurchaseOrder)
            .where(PurchaseOrder.order_no.in_(source_nos), PurchaseOrder.is_deleted == 0)
            .order_by(PurchaseOrder.id.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def _resolve_group(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        order: PurchaseOrder | None,
    ) -> PurchaseRequestSplitGroup | None:
        group_id = cls._as_int(cls._value(payload, 'groupId', 'splitGroupId'))
        if group_id:
            group = await cls._get_group_by_id(db, group_id)
            if group is not None:
                return group

        source_nos = cls._source_no_candidates(payload)
        conditions = []
        if source_nos:
            conditions.append(PurchaseRequestSplitGroup.group_no.in_(source_nos))
        if order is not None:
            conditions.append(PurchaseRequestSplitGroup.order_id == int(order.id))
            conditions.append(PurchaseRequestSplitGroup.order_no == order.order_no)
        if not conditions:
            return None
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(or_(*conditions), PurchaseRequestSplitGroup.is_deleted == 0)
            .order_by(PurchaseRequestSplitGroup.id.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def _get_order_by_id(cls, db: AsyncSession, order_id: int) -> PurchaseOrder | None:
        result = await db.execute(
            select(PurchaseOrder).where(PurchaseOrder.id == int(order_id), PurchaseOrder.is_deleted == 0).limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def _get_group_by_id(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup | None:
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(PurchaseRequestSplitGroup.id == int(group_id), PurchaseRequestSplitGroup.is_deleted == 0)
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    def _quote_list(cls, payload: dict[str, Any]) -> list[dict[str, Any]]:
        value = cls._value(payload, 'quoteResults', 'quote_results', 'quotes', 'supplierQuotes')
        if value is None and isinstance(payload.get('data'), list):
            value = payload.get('data')
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            return [value]
        return [payload] if any(cls._value(payload, key) is not None for key in ('supplierCode', 'price', 'totalPrice')) else []

    @classmethod
    def _source_no_candidates(cls, payload: dict[str, Any]) -> list[str]:
        values = [
            cls._text(cls._value(payload, 'orderNo', 'order_no', 'purchaseOrderNo')),
            cls._text(cls._value(payload, 'groupNo', 'group_no', 'splitGroupNo')),
            cls._text(cls._value(payload, 'requestNo', 'request_no')),
            cls._text(cls._value(payload, 'externalInquiryId', 'external_inquiry_id')),
        ]
        request_key = cls._text(cls._value(payload, 'requestKey', 'request_key'))
        supplier_code = cls._text(cls._value(payload, 'supplierCode', 'supplier_code', 'partnerCode'))
        if request_key:
            values.append(request_key)
            normalized = request_key[:-7] if request_key.endswith('-direct') else request_key
            values.append(normalized)
            if supplier_code and normalized.endswith(f'-{supplier_code}'):
                values.append(normalized[: -(len(supplier_code) + 1)])
        return [item for item in dict.fromkeys(values) if item]

    @classmethod
    def _build_idempotency_key(cls, event_type: str, payload: dict[str, Any]) -> str:
        explicit = cls._text(
            cls._value(
                payload,
                'eventId',
                'event_id',
                'messageId',
                'externalMessageId',
                'exceptionId',
                'exception_id',
            )
        )
        if not explicit and isinstance(payload.get('exception'), dict):
            explicit = cls._text(cls._value(payload['exception'], 'id', 'exceptionId', 'exception_id'))
        if explicit:
            return f'{event_type}|{explicit}'
        parts = [
            event_type,
            cls._text(cls._value(payload, 'requestKey', 'request_key')),
            cls._text(cls._value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')),
            cls._text(cls._value(payload, 'orderSupplierId', 'order_supplier_id')),
            cls._text(cls._value(payload, 'taskId', 'task_id')),
            cls._text(cls._value(payload, 'orderId', 'purchaseOrderId', 'groupId', 'splitGroupId')),
        ]
        compact = [part for part in parts if part]
        if len(compact) > 1:
            return '|'.join(compact)
        fingerprint = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
        ).hexdigest()[:24]
        return f'{event_type}|{fingerprint}'

    @classmethod
    def _stage_for_event(cls, event_type: str) -> str:
        if event_type in cls.QUOTE_EVENTS:
            return 'quote'
        if event_type in cls.ACCEPT_EVENTS or event_type in cls.REJECT_EVENTS or event_type in cls.TIMEOUT_EVENTS:
            return 'accept'
        return 'followup'

    @classmethod
    def _status_for_event(cls, event_type: str) -> str:
        if event_type in cls.QUOTE_EVENTS:
            return 'quote_replied'
        if event_type in cls.ACCEPT_EVENTS:
            return 'accepted'
        if event_type in cls.REJECT_EVENTS:
            return 'rejected'
        if event_type in cls.TIMEOUT_EVENTS:
            return 'timeout'
        if event_type in cls.FOLLOWUP_EXCEPTION_EVENTS:
            return 'followup_exception'
        return 'callback_received'

    @classmethod
    def _summary(cls, payload: dict[str, Any], event_type: str) -> str:
        summary = cls._text(cls._value(payload, 'summary', 'message', 'remark', 'reason'))
        return summary or f'采购 AI 回调：{event_type}'

    @classmethod
    def _supplier_code(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return cls._text(cls._value(payload, 'supplierCode', 'supplier_code', 'partnerCode')) or (
            partner.partner_code if partner is not None else None
        )

    @classmethod
    def _supplier_name(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return cls._text(cls._value(payload, 'supplierName', 'supplier_name', 'partnerName')) or (
            partner.partner_name if partner is not None else None
        )

    @staticmethod
    def _normalize_event_type(value: Any) -> str:
        return str(value or '').strip() or 'procurement_ai_callback'

    @staticmethod
    def _value(payload: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in payload:
                return payload.get(key)
        return None

    @staticmethod
    def _text(value: Any) -> str | None:
        if value is None:
            return None
        normalized = str(value).strip()
        return normalized or None

    @staticmethod
    def _as_int(value: Any) -> int | None:
        try:
            return int(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @classmethod
    def _normalize_exception_level(cls, value: Any) -> str:
        normalized = (cls._text(value) or 'normal').lower()
        return {
            '一般': 'normal',
            '普通': 'normal',
            '正常': 'normal',
            '重要': 'important',
            '较重': 'important',
            '紧急': 'urgent',
            '严重': 'urgent',
            '高': 'urgent',
        }.get(normalized, normalized if normalized in {'urgent', 'important', 'normal'} else 'normal')

    @staticmethod
    def _json_dumps(value: Any) -> str | None:
        if value in (None, ''):
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False, default=str)

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        def normalize_datetime(parsed: datetime) -> datetime:
            if parsed.tzinfo is not None:
                return parsed.astimezone().replace(tzinfo=None)
            return parsed

        if isinstance(value, datetime):
            return normalize_datetime(value)
        if not value:
            return None
        try:
            return normalize_datetime(datetime.fromisoformat(str(value).replace('Z', '+00:00')))
        except ValueError:
            return None
