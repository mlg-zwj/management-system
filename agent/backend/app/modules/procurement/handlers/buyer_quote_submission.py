"""采购报价结果提交到 ERP 后的本地状态事务。"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import get_settings
from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import buyer_quote_result_payloads
from backend.app.modules.procurement.core import assignment_requires_price
from backend.app.modules.procurement.handlers import erp_callback_outbox

AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
QueueCallback = Callable[..., Awaitable[Any]]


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
        payload["detailsWithQuotes"] = buyer_quote_result_payloads.details_with_quotes(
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


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str):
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
