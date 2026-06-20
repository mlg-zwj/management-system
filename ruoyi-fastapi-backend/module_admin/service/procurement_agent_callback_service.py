from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.service.procurement_agent_callback_event_service import ProcurementAgentCallbackEventService
from module_admin.service.procurement_agent_callback_ledger_service import ProcurementAgentCallbackLedgerService
from module_admin.service.procurement_agent_callback_payload_service import ProcurementAgentCallbackPayloadService
from module_admin.service.procurement_agent_callback_resolution_service import ProcurementAgentCallbackResolutionService


class ProcurementAgentCallbackService:
    """Facade for Agent procurement AI callbacks inside ERP ownership boundaries."""

    QUOTE_EVENTS = ProcurementAgentCallbackPayloadService.QUOTE_EVENTS
    ACCEPT_EVENTS = ProcurementAgentCallbackPayloadService.ACCEPT_EVENTS
    REJECT_EVENTS = ProcurementAgentCallbackPayloadService.REJECT_EVENTS
    TIMEOUT_EVENTS = ProcurementAgentCallbackPayloadService.TIMEOUT_EVENTS
    FOLLOWUP_EXCEPTION_EVENTS = ProcurementAgentCallbackPayloadService.FOLLOWUP_EXCEPTION_EVENTS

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
        return await ProcurementAgentCallbackLedgerService.get_existing_message(db, idempotency_key)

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
        return await ProcurementAgentCallbackLedgerService.resolve_dispatch(
            db,
            payload,
            event_type=event_type,
            partner=partner,
            order=order,
            group=group,
        )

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
        ProcurementAgentCallbackLedgerService.refresh_dispatch_from_callback(
            dispatch,
            payload,
            event_type=event_type,
            partner=partner,
            order=order,
            group=group,
            now=now,
        )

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
        return await ProcurementAgentCallbackLedgerService.add_message(
            db,
            dispatch,
            payload,
            event_type=event_type,
            idempotency_key=idempotency_key,
            now=now,
        )

    @classmethod
    async def _apply_quote_results(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        return await ProcurementAgentCallbackEventService.apply_quote_results(db, payload, group=group, now=now)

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
        return await ProcurementAgentCallbackEventService.apply_order_acceptance(
            db,
            payload,
            order=order,
            group=group,
            now=now,
        )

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
        return await ProcurementAgentCallbackEventService.apply_exception_event(
            db,
            payload,
            event_type=event_type,
            order=order,
            group=group,
            now=now,
        )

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
        return await ProcurementAgentCallbackEventService.create_supplier_followup_exception(
            db,
            payload,
            partner=partner,
            order=order,
            group=group,
        )

    @classmethod
    async def _resolve_partner(cls, db: AsyncSession, payload: dict[str, Any]) -> Partner | None:
        return await ProcurementAgentCallbackResolutionService.resolve_partner(db, payload)

    @classmethod
    async def _resolve_order(cls, db: AsyncSession, payload: dict[str, Any]) -> PurchaseOrder | None:
        return await ProcurementAgentCallbackResolutionService.resolve_order(db, payload)

    @classmethod
    async def _resolve_group(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        order: PurchaseOrder | None,
    ) -> PurchaseRequestSplitGroup | None:
        return await ProcurementAgentCallbackResolutionService.resolve_group(db, payload, order=order)

    @classmethod
    async def _get_order_by_id(cls, db: AsyncSession, order_id: int) -> PurchaseOrder | None:
        return await ProcurementAgentCallbackResolutionService.get_order_by_id(db, order_id)

    @classmethod
    async def _get_group_by_id(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup | None:
        return await ProcurementAgentCallbackResolutionService.get_group_by_id(db, group_id)

    @classmethod
    def _quote_list(cls, payload: dict[str, Any]) -> list[dict[str, Any]]:
        return ProcurementAgentCallbackPayloadService.quote_list(payload)

    @classmethod
    def _source_no_candidates(cls, payload: dict[str, Any]) -> list[str]:
        return ProcurementAgentCallbackPayloadService.source_no_candidates(payload)

    @classmethod
    def _build_idempotency_key(cls, event_type: str, payload: dict[str, Any]) -> str:
        return ProcurementAgentCallbackPayloadService.build_idempotency_key(event_type, payload)

    @classmethod
    def _stage_for_event(cls, event_type: str) -> str:
        return ProcurementAgentCallbackPayloadService.stage_for_event(event_type)

    @classmethod
    def _status_for_event(cls, event_type: str) -> str:
        return ProcurementAgentCallbackPayloadService.status_for_event(event_type)

    @classmethod
    def _summary(cls, payload: dict[str, Any], event_type: str) -> str:
        return ProcurementAgentCallbackPayloadService.summary(payload, event_type)

    @classmethod
    def _supplier_code(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return ProcurementAgentCallbackPayloadService.supplier_code(payload, partner)

    @classmethod
    def _supplier_name(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return ProcurementAgentCallbackPayloadService.supplier_name(payload, partner)

    @staticmethod
    def _normalize_event_type(value: Any) -> str:
        return ProcurementAgentCallbackPayloadService.normalize_event_type(value)

    @staticmethod
    def _value(payload: dict[str, Any], *keys: str) -> Any:
        return ProcurementAgentCallbackPayloadService.value(payload, *keys)

    @staticmethod
    def _text(value: Any) -> str | None:
        return ProcurementAgentCallbackPayloadService.text(value)

    @staticmethod
    def _as_int(value: Any) -> int | None:
        return ProcurementAgentCallbackPayloadService.as_int(value)

    @staticmethod
    def _number(value: Any) -> float | None:
        return ProcurementAgentCallbackPayloadService.number(value)

    @classmethod
    def _normalize_exception_level(cls, value: Any) -> str:
        return ProcurementAgentCallbackPayloadService.normalize_exception_level(value)

    @staticmethod
    def _json_dumps(value: Any) -> str | None:
        return ProcurementAgentCallbackPayloadService.json_dumps(value)

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        return ProcurementAgentCallbackPayloadService.parse_datetime(value)
