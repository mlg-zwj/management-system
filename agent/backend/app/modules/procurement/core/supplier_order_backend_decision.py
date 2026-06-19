"""供应商后端决策状态计划。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SupplierBackendDecisionPlan:
    decision_status: str
    return_status: str
    assignment_status: str | None
    next_supplier_status: str | None
    order_status: str
    order_closed_reason: str | None
    terminal_event_type: str | None


def backend_decision_plan(
    *,
    event_type: str,
    has_next_supplier: bool,
) -> SupplierBackendDecisionPlan:
    if has_next_supplier:
        return SupplierBackendDecisionPlan(
            decision_status="next_supplier_published",
            return_status="next_supplier_published",
            assignment_status=_assignment_status(event_type),
            next_supplier_status="published",
            order_status="awaiting_supplier_acceptance",
            order_closed_reason=None,
            terminal_event_type=None,
        )
    return SupplierBackendDecisionPlan(
        decision_status="no_supplier_available",
        return_status="no_supplier_accepted",
        assignment_status=_assignment_status(event_type),
        next_supplier_status=None,
        order_status="no_supplier_accepted",
        order_closed_reason="no_supplier_accepted",
        terminal_event_type="no_supplier_accepted",
    )


def _assignment_status(event_type: str) -> str | None:
    if event_type == "supplier_reply_timeout":
        return "supplier_timeout_pending_backend_decision"
    return None
