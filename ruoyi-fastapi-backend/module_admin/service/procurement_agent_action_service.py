from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import PurchaseSupplierAiDispatch
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_action_support_service import ProcurementAgentActionSupportService
from module_admin.service.procurement_agent_buyer_action_service import ProcurementAgentBuyerActionService
from module_admin.service.procurement_agent_supplier_action_service import ProcurementAgentSupplierActionService


class ProcurementAgentActionService(ProcurementAgentActionSupportService):
    """Stable facade for current-user procurement AI actions."""

    @classmethod
    async def handle_action(
        cls,
        db: AsyncSession,
        *,
        action_name: str,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        payload = dict(payload or {})
        handlers = {
            'dispatch_quote': cls.dispatch_quote,
            'submit_quote_results': cls.submit_quote_results,
            'award_supplier_acceptance': cls.award_supplier_acceptance,
            'supplier_reply': cls.supplier_reply,
            'supplier_exception': cls.supplier_exception,
            'followup_status': cls.followup_status,
        }
        handler = handlers.get(action_name)
        if handler is None:
            raise ServiceException(message=f'未知采购 AI action: {action_name}')
        return await handler(db, payload=payload, current_user=current_user)

    @classmethod
    async def dispatch_quote(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentBuyerActionService.dispatch_quote(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _preview_split_group_route(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        source: dict[str, Any],
        suppliers: list[dict[str, Any]],
    ):
        return await ProcurementAgentBuyerActionService._preview_split_group_route(
            db,
            payload=payload,
            source=source,
            suppliers=suppliers,
        )

    @classmethod
    def _build_priced_split_group_award_payload(
        cls,
        *,
        payload: dict[str, Any],
        route_preview,
        idempotency_key: str,
    ) -> dict[str, Any] | None:
        return ProcurementAgentBuyerActionService._build_priced_split_group_award_payload(
            payload=payload,
            route_preview=route_preview,
            idempotency_key=idempotency_key,
        )

    @classmethod
    def _dispatch_quote_auto_award_enabled(cls, payload: dict[str, Any]) -> bool:
        return ProcurementAgentBuyerActionService._dispatch_quote_auto_award_enabled(payload)

    @classmethod
    def _dispatch_quote_force_inquiry(cls, payload: dict[str, Any]) -> bool:
        return ProcurementAgentBuyerActionService._dispatch_quote_force_inquiry(payload)

    @classmethod
    def _default_pricing_mode(cls, biz_type: Any) -> str:
        return ProcurementAgentBuyerActionService._default_pricing_mode(biz_type)

    @classmethod
    async def submit_quote_results(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentBuyerActionService.submit_quote_results(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def award_supplier_acceptance(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentBuyerActionService.award_supplier_acceptance(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _close_loser_dispatches_after_award(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        selected_supplier_id: int,
        source: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> int:
        return await ProcurementAgentBuyerActionService._close_loser_dispatches_after_award(
            db,
            group_id=group_id,
            selected_supplier_id=selected_supplier_id,
            source=source,
            current_user=current_user,
        )

    @classmethod
    async def supplier_reply(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService.supplier_reply(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def supplier_exception(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService.supplier_exception(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _create_supplier_delivery_exception_from_payload(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        partner_id: int,
        current_user: CurrentUserModel,
    ) -> int | None:
        return await ProcurementAgentSupplierActionService._create_supplier_delivery_exception_from_payload(
            db,
            payload=payload,
            partner_id=partner_id,
            current_user=current_user,
        )

    @classmethod
    async def followup_status(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService.followup_status(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _record_supplier_quote(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService._record_supplier_quote(
            db,
            payload=payload,
            dispatch=dispatch,
            idempotency_key=idempotency_key,
            current_user=current_user,
        )

    @classmethod
    def _quote_reply_payload_with_erp_delivery(
        cls,
        *,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return ProcurementAgentSupplierActionService._quote_reply_payload_with_erp_delivery(
            dispatch=dispatch,
            payload=payload,
        )

    @classmethod
    async def _record_supplier_order_reply(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
        accepted: bool,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService._record_supplier_order_reply(
            db,
            payload=payload,
            dispatch=dispatch,
            idempotency_key=idempotency_key,
            current_user=current_user,
            accepted=accepted,
        )

    @classmethod
    async def _order_reply_payload_with_erp_delivery(
        cls,
        db: AsyncSession,
        *,
        order_id: int,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService._order_reply_payload_with_erp_delivery(
            db,
            order_id=order_id,
            dispatch=dispatch,
            payload=payload,
        )

    @classmethod
    async def _erp_order_delivery_text(cls, db: AsyncSession, order_id: int) -> str | None:
        return await ProcurementAgentSupplierActionService._erp_order_delivery_text(db, order_id)

    @classmethod
    def _payload_delivery_text(cls, payload: Any) -> str | None:
        return ProcurementAgentSupplierActionService._payload_delivery_text(payload)

    @staticmethod
    def _remove_delivery_fields(payload: dict[str, Any]) -> None:
        ProcurementAgentSupplierActionService._remove_delivery_fields(payload)

    @classmethod
    async def _record_supplier_shipment(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentSupplierActionService._record_supplier_shipment(
            db,
            payload=payload,
            dispatch=dispatch,
            idempotency_key=idempotency_key,
            current_user=current_user,
        )

    @classmethod
    def _delivery_model_from_supplier_reply(
        cls,
        payload: dict[str, Any],
        *,
        order_id: int,
    ) -> PurchaseSupplierDeliveryModel:
        return ProcurementAgentSupplierActionService._delivery_model_from_supplier_reply(
            payload,
            order_id=order_id,
        )
