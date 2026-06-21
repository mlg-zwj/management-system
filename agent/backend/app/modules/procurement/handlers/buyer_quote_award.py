"""采购员报价提交与截单下单编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings, get_settings
from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import (
    buyer_quote_award_payloads,
    buyer_quote_result_payloads,
)

UTC = timezone.utc
AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
EnrichedQuoteResults = Callable[..., Awaitable[list[dict[str, Any]]]]
SubmitQuoteResultsToErp = Callable[..., Awaitable[bool]]
CallErpProcurementAction = Callable[..., dict[str, Any]]
AwardExternalProcurementOrder = Callable[..., Awaitable[dict[str, Any] | None]]
PurchaseOrderPayload = Callable[[ProcurementPurchaseOrder | None], dict[str, Any] | None]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]


async def submit_quotes_to_erp(
    session_factory: Callable[[], AsyncSession],
    purchase_order_id: str | UUID,
    *,
    erp_token: str | None,
    direct_award: bool,
    settings: Settings | None,
    default_reply_timeout_minutes: int,
    assignments_for_order: AssignmentsForOrder,
    enriched_quote_results: EnrichedQuoteResults,
    submit_quote_results_to_erp: SubmitQuoteResultsToErp,
    call_erp_procurement_action: CallErpProcurementAction,
    award_external_procurement_order: AwardExternalProcurementOrder,
    purchase_order_payload: PurchaseOrderPayload,
    order_supplier_payload: OrderSupplierPayload,
) -> dict[str, Any] | None:
    runtime_settings = settings or get_settings()
    now = datetime.now(UTC)
    local_award_payload: dict[str, Any] | None = None
    async with session_factory() as session:
        order = await session.get(ProcurementPurchaseOrder, UUID(str(purchase_order_id)))
        if order is None:
            return None
        quote_results = _list_dicts(_dict(order.payload).get("quoteResults"))
        assignments = await assignments_for_order(session, order.id)
        enriched_quotes = await enriched_quote_results(
            session,
            quote_results=quote_results,
            assignments=assignments,
        )
        erp_submit_result: dict[str, Any] | None = None
        erp_award_result: dict[str, Any] | None = None
        if direct_award:
            if not (erp_token or "").strip():
                raise ValueError("缺少 ERP 登录 token，不能截单比价并下单。请重新登录后再试。")
            quote_payload = buyer_quote_award_payloads.erp_quote_results_action_payload(
                order,
                enriched_quotes,
                now=now,
            )
            selected_quote = buyer_quote_result_payloads.best_quote_result(enriched_quotes)
            award_payload = buyer_quote_award_payloads.erp_award_action_payload(
                order,
                selected_quote,
                now=now,
            )
            erp_submit_result = call_erp_procurement_action(
                runtime_settings,
                erp_token=erp_token,
                path="/api/agent/procurement/actions/quote-results",
                payload=quote_payload,
                idempotency_key=buyer_quote_award_payloads.quote_action_idempotency_key(
                    order,
                    enriched_quotes,
                ),
            )
            erp_award_result = call_erp_procurement_action(
                runtime_settings,
                erp_token=erp_token,
                path="/api/agent/procurement/actions/award",
                payload=award_payload,
                idempotency_key=buyer_quote_award_payloads.award_action_idempotency_key(
                    award_payload
                ),
            )
            local_award_payload = buyer_quote_award_payloads.local_award_payload(
                order,
                selected_quote,
                erp_submit_result=erp_submit_result,
                erp_award_result=erp_award_result,
                now=now,
                default_reply_timeout_minutes=default_reply_timeout_minutes,
            )
        await submit_quote_results_to_erp(
            session,
            order=order,
            now=now,
            auto_submitted=False,
            queue_callback=not direct_award,
            erp_action_result=erp_submit_result,
            award_action_result=erp_award_result,
            quote_results_override=enriched_quotes if direct_award else None,
        )
        await session.commit()
        await session.refresh(order)
        assignments = await assignments_for_order(session, order.id)
        order_payload = purchase_order_payload(order)
        if order_payload is not None:
            order_payload["assignments"] = [
                order_supplier_payload(assignment, order) for assignment in assignments
            ]
    if local_award_payload is not None:
        awarded = await award_external_procurement_order(
            purchase_order_id,
            local_award_payload,
        )
        if awarded is not None and isinstance(awarded.get("order"), dict):
            awarded_order = dict(awarded["order"])
            assignments = awarded.get("assignments")
            if isinstance(assignments, list):
                awarded_order["assignments"] = assignments
            return awarded_order
    return order_payload
def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str):
        import json

        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
