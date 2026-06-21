from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.service.procurement_agent_callback_payload_service import ProcurementAgentCallbackPayloadService


class ProcurementAgentCallbackLedgerService:
    """Persist callback dispatch/message ledger records and idempotency checks."""

    @staticmethod
    async def get_existing_message(db: AsyncSession, idempotency_key: str) -> PurchaseSupplierAiMessage | None:
        result = await db.execute(
            select(PurchaseSupplierAiMessage)
            .where(PurchaseSupplierAiMessage.external_message_id == idempotency_key)
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def resolve_dispatch(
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
        external_order_id = ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')
        )
        external_session_id = ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'externalSessionId', 'external_session_id', 'sessionId')
        )
        request_key = ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'requestKey', 'request_key')
        )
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
            supplier_code=ProcurementAgentCallbackPayloadService.supplier_code(payload, partner),
            supplier_name=ProcurementAgentCallbackPayloadService.supplier_name(payload, partner),
            stage=ProcurementAgentCallbackPayloadService.stage_for_event(event_type),
            status=ProcurementAgentCallbackPayloadService.status_for_event(event_type),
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

    @staticmethod
    def refresh_dispatch_from_callback(
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
        *,
        event_type: str,
        partner: Partner | None,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> None:
        dispatch.stage = ProcurementAgentCallbackPayloadService.stage_for_event(event_type)
        dispatch.status = ProcurementAgentCallbackPayloadService.status_for_event(event_type)
        dispatch.payload = dispatch.payload or payload
        dispatch.external_order_id = dispatch.external_order_id or ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')
        )
        dispatch.external_session_id = dispatch.external_session_id or ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'externalSessionId', 'external_session_id', 'sessionId')
        )
        dispatch.supplier_id = dispatch.supplier_id or (
            int(partner.id) if partner is not None and partner.id is not None else 0
        )
        dispatch.supplier_code = dispatch.supplier_code or ProcurementAgentCallbackPayloadService.supplier_code(
            payload, partner
        )
        dispatch.supplier_name = dispatch.supplier_name or ProcurementAgentCallbackPayloadService.supplier_name(
            payload, partner
        )
        if group is not None:
            dispatch.source_type = 'split_group'
            dispatch.source_id = int(group.id)
            dispatch.source_no = group.group_no
        elif order is not None and dispatch.source_type == 'callback':
            dispatch.source_type = 'purchase_order'
            dispatch.source_id = int(order.id)
            dispatch.source_no = order.order_no
        dispatch.updated_at = now

    @staticmethod
    async def add_message(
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
            content=ProcurementAgentCallbackPayloadService.summary(payload, event_type),
            payload=payload,
            sender_name='Agent',
            sequence_no=int(max_sequence or 0) + 1,
            occurred_at=ProcurementAgentCallbackPayloadService.parse_datetime(
                ProcurementAgentCallbackPayloadService.value(payload, 'occurredAt', 'occurred_at', 'createdAt')
            )
            or now,
            created_at=now,
        )
        db.add(message)
        return message
