"""供应商报价拒单后的订单状态计划。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SupplierQuoteRejectionPlan:
    order_status: str
    needs_backend_decision: bool


def supplier_quote_rejection_plan(
    *,
    has_quote_results: bool,
    has_published_assignments: bool,
) -> SupplierQuoteRejectionPlan:
    if has_quote_results:
        return SupplierQuoteRejectionPlan(
            order_status="awaiting_backend_order",
            needs_backend_decision=False,
        )
    if has_published_assignments:
        return SupplierQuoteRejectionPlan(
            order_status="quote_collecting",
            needs_backend_decision=False,
        )
    return SupplierQuoteRejectionPlan(
        order_status="quote_rejected_pending_backend_decision",
        needs_backend_decision=True,
    )
