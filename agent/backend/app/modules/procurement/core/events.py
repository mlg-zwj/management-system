"""采购领域事件契约。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

ProcurementEventType = Literal[
    "ProcurementOrderPublished",
    "SupplierQuoteSubmitted",
    "SupplierOrderAccepted",
    "SupplierOrderRejected",
    "SupplierReplyTimedOut",
    "SupplierShipmentRecorded",
    "SupplierExceptionReported",
]


@dataclass(frozen=True)
class DomainEvent:
    event_type: ProcurementEventType
    source: str
    correlation_id: str
    actor: dict[str, Any] = field(default_factory=dict)
    payload: dict[str, Any] = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def procurement_order_published_event(
    assignment: dict[str, Any],
    *,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="ProcurementOrderPublished",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="published"),
        actor=actor or {},
        payload={"assignment": assignment},
    )


def supplier_order_accepted_event(
    assignment: dict[str, Any],
    *,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierOrderAccepted",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="accepted"),
        actor=actor or {},
        payload={"assignment": assignment},
    )


def supplier_quote_submitted_event(
    assignment: dict[str, Any],
    *,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierQuoteSubmitted",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="quoted"),
        actor=actor or {},
        payload={"assignment": assignment},
    )


def supplier_order_rejected_event(
    assignment: dict[str, Any],
    *,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierOrderRejected",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="rejected"),
        actor=actor or {},
        payload={"assignment": assignment},
    )


def supplier_reply_timed_out_event(
    assignment: dict[str, Any],
    *,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierReplyTimedOut",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="timeout"),
        actor=actor or {},
        payload={"assignment": assignment},
    )


def supplier_order_shipment_recorded_event(
    assignment: dict[str, Any],
    *,
    shipment_payload: dict[str, Any] | None = None,
    erp_result: dict[str, Any] | None = None,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierShipmentRecorded",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="shipment"),
        actor=actor or {},
        payload={
            "assignment": assignment,
            "shipment": shipment_payload or {},
            "erpResult": erp_result or {},
        },
    )


def supplier_exception_reported_event(
    assignment: dict[str, Any],
    *,
    exception: dict[str, Any] | None = None,
    source: str = "procurement_orders",
    actor: dict[str, Any] | None = None,
) -> DomainEvent:
    return DomainEvent(
        event_type="SupplierExceptionReported",
        source=source,
        correlation_id=_assignment_correlation_id(assignment, suffix="exception"),
        actor=actor or {},
        payload={"assignment": assignment, "exception": exception or {}},
    )


def _assignment_correlation_id(assignment: dict[str, Any], *, suffix: str) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    return str(
        payload.get("requestKey")
        or order.get("requestKey")
        or assignment.get("purchaseOrderId")
        or assignment.get("id")
        or suffix
    )
