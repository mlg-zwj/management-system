"""采购员报价提交与截单下单编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings, get_settings
from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder, ProcurementSupplier
from backend.app.modules.procurement.adapters import erp_buyer_actions
from backend.app.modules.procurement.core import assignment_requires_price
from backend.app.modules.procurement.handlers import erp_callback_outbox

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
QueueCallback = Callable[..., Awaitable[Any]]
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
            quote_payload = erp_buyer_actions.erp_quote_results_action_payload(
                order,
                enriched_quotes,
                now=now,
            )
            selected_quote = erp_buyer_actions.best_quote_result(enriched_quotes)
            award_payload = erp_buyer_actions.erp_award_action_payload(
                order,
                selected_quote,
                now=now,
            )
            erp_submit_result = call_erp_procurement_action(
                runtime_settings,
                erp_token=erp_token,
                path="/api/agent/procurement/actions/quote-results",
                payload=quote_payload,
                idempotency_key=erp_buyer_actions.quote_action_idempotency_key(
                    order,
                    enriched_quotes,
                ),
            )
            erp_award_result = call_erp_procurement_action(
                runtime_settings,
                erp_token=erp_token,
                path="/api/agent/procurement/actions/award",
                payload=award_payload,
                idempotency_key=erp_buyer_actions.award_action_idempotency_key(award_payload),
            )
            local_award_payload = erp_buyer_actions.local_award_payload(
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


async def submit_quote_results_to_erp(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    now: datetime,
    auto_submitted: bool,
    assignments_for_order: AssignmentsForOrder,
    queue_callback: QueueCallback | None = None,
    queue_callback_row: bool = True,
    erp_action_result: dict[str, Any] | None = None,
    award_action_result: dict[str, Any] | None = None,
    quote_results_override: list[dict[str, Any]] | None = None,
) -> bool:
    if order.status == "quote_submitted_to_erp":
        return False

    settings = get_settings()
    payload = _dict(order.payload)
    quote_results = quote_results_override or _list_dicts(payload.get("quoteResults"))
    if not quote_results:
        raise ValueError("当前订单还没有可提交给 ERP 的供应商报价。")
    if quote_results_override is not None:
        payload["quoteResults"] = quote_results
        payload["detailsWithQuotes"] = erp_buyer_actions.details_with_quotes(
            payload.get("details"),
            quote_results,
        )

    callback_payload = {
        "eventType": "quote_results_submitted",
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "quoteResults": quote_results,
        "detailsWithQuotes": _list_dicts(payload.get("detailsWithQuotes")),
        "submittedAt": now.isoformat(),
        "autoSubmitted": auto_submitted,
    }
    callback = queue_callback or erp_callback_outbox.queue_callback
    if queue_callback_row:
        await callback(
            session,
            event_type="quote_results_submitted",
            aggregate_type="procurement_purchase_order",
            aggregate_id=str(order.id),
            callback_path=settings.procurement_callback_quote_path,
            payload=callback_payload,
            now=now,
        )

    payload["quoteSubmittedToErp"] = callback_payload
    if erp_action_result is not None:
        payload["quoteSubmitActionResult"] = erp_action_result
    if award_action_result is not None:
        payload["awardActionResult"] = award_action_result
    payload["backendReturn"] = {
        "type": "quote_results_auto_submitted" if auto_submitted else "quote_results_submitted",
        "status": "submitted_to_erp",
        "message": (
            "询价窗口已到期，系统已自动提交已收集报价给 ERP 排序比价。"
            if auto_submitted
            else "已将已收集报价提交给 ERP 比价。"
        ),
        "autoSubmitted": auto_submitted,
        "updatedAt": now.isoformat(),
    }
    payload["backendDecision"] = {
        "type": "quote_results_submitted",
        "status": "waiting_erp_award",
        "decisionLogic": "erp_sorting",
        "message": "报价结果已交给 ERP 排序比价，等待 ERP 返回正式下单供应商。",
        "autoSubmitted": auto_submitted,
        "updatedAt": now.isoformat(),
    }
    order.payload = payload
    order.status = "quote_submitted_to_erp"
    order.submitted_at = now

    assignments = await assignments_for_order(session, order.id)
    for assignment in assignments:
        if not assignment_requires_price(assignment):
            continue
        assignment.status = "submitted_to_erp"
        assignment.submitted_at = now
        assignment.closed_at = now
        assignment.closed_reason = "quote_submitted_to_erp"
        assignment.payload = {
            **_dict(assignment.payload),
            "closedReason": "quote_submitted_to_erp",
            "closedAt": now.isoformat(),
            "autoSubmittedToErp": auto_submitted,
        }
    await session.flush()
    return True


async def enriched_quote_results(
    session: AsyncSession,
    *,
    quote_results: list[dict[str, Any]],
    assignments: list[ProcurementOrderSupplier],
) -> list[dict[str, Any]]:
    assignments_by_id = {str(item.id): item for item in assignments}
    enriched: list[dict[str, Any]] = []
    for quote in quote_results:
        item = dict(quote)
        assignment = assignments_by_id.get(str(item.get("orderSupplierId") or ""))
        supplier: ProcurementSupplier | None = None
        if assignment is not None:
            supplier = await session.get(ProcurementSupplier, assignment.supplier_id)
            item.setdefault("supplierCode", assignment.supplier_code)
            item.setdefault("supplierName", assignment.supplier_name)
        if supplier is not None and supplier.external_supplier_id is not None:
            item["externalSupplierId"] = supplier.external_supplier_id
            item["partnerId"] = supplier.external_supplier_id
            item["supplierId"] = supplier.external_supplier_id
        total_price = erp_buyer_actions.quote_total_price(item)
        if total_price is not None:
            item["totalPrice"] = total_price
        enriched.append(item)
    return enriched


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
