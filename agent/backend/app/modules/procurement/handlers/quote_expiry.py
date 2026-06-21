"""采购报价到期处理。"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select

from backend.app.config.settings import Settings
from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.core import assignment_requires_price

UTC = timezone.utc
SessionFactory = Callable[[], Any]
AssignmentsForOrder = Callable[[Any, UUID], Awaitable[list[ProcurementOrderSupplier]]]
SubmitQuoteResultsToErp = Callable[..., Awaitable[bool]]
SubmitQuotesToErp = Callable[..., Awaitable[dict[str, Any] | None]]
PurchaseOrderPayload = Callable[[ProcurementPurchaseOrder | None], dict[str, Any] | None]


async def expire_due_quote_orders(
    session_factory: SessionFactory,
    *,
    erp_token: str | None,
    settings: Settings,
    assignments_for_order: AssignmentsForOrder,
    submit_quote_results_to_erp: SubmitQuoteResultsToErp,
    submit_quotes_to_erp: SubmitQuotesToErp,
    purchase_order_payload: PurchaseOrderPayload,
) -> list[dict[str, Any]]:
    now = datetime.now(UTC)
    expired: list[ProcurementPurchaseOrder] = []
    direct_award_order_ids: list[UUID] = []
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementPurchaseOrder).where(
                ProcurementPurchaseOrder.business_stage == "quote",
                ProcurementPurchaseOrder.status.in_({"quote_collecting", "awaiting_backend_order"}),
                ProcurementPurchaseOrder.quote_expires_at.is_not(None),
                ProcurementPurchaseOrder.quote_expires_at <= now,
            )
        )
        for order in result.scalars().all():
            payload = _dict(order.payload)
            if _list_dicts(payload.get("quoteResults")):
                if (erp_token or "").strip():
                    direct_award_order_ids.append(order.id)
                    continue
                await submit_quote_results_to_erp(
                    session,
                    order=order,
                    now=now,
                    auto_submitted=True,
                )
                expired.append(order)
                continue

            assignments = await assignments_for_order(session, order.id)
            for assignment in assignments:
                if assignment_requires_price(assignment) and assignment.status in {
                    "published",
                    "quoted",
                    "rejected",
                }:
                    assignment.status = "expired"
                    assignment.closed_at = now
                    assignment.closed_reason = "quote_expired"
                    assignment.payload = {
                        **_dict(assignment.payload),
                        "closedReason": "quote_expired",
                        "closedAt": now.isoformat(),
                    }
            payload["backendReturn"] = {
                "type": "quote_expired",
                "status": "quote_expired",
                "message": "询价窗口已过期，供应商不能继续提交报价。",
                "updatedAt": now.isoformat(),
            }
            order.payload = payload
            order.status = "quote_expired"
            order.closed_at = now
            order.closed_reason = "quote_expired"
            expired.append(order)
        await session.commit()
        for order in expired:
            await session.refresh(order)
        expired_payloads = [
            item for item in (purchase_order_payload(order) for order in expired) if item is not None
        ]

    direct_award_payloads: list[dict[str, Any]] = []
    for order_id in direct_award_order_ids:
        awarded = await submit_quotes_to_erp(
            order_id,
            erp_token=erp_token,
            direct_award=True,
            settings=settings,
        )
        if awarded is not None:
            direct_award_payloads.append(awarded)
    return expired_payloads + direct_award_payloads


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]
