"""供应商拒单、拒价、超时和后端决策事务。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import get_settings
from backend.app.db.models import (
    ExternalCallbackOutbox,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters import (
    supplier_order_lifecycle_payloads,
    supplier_quote_payloads,
)
from backend.app.modules.procurement.core.supplier_order_backend_decision import (
    backend_decision_plan,
)
from backend.app.modules.procurement.core.supplier_quote_rejection_plan import (
    supplier_quote_rejection_plan,
)
from backend.app.modules.procurement.handlers import erp_callback_outbox

AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
NextQueuedSupplier = Callable[
    [AsyncSession, UUID],
    Awaitable[ProcurementOrderSupplier | None],
]
QueueCallback = Callable[..., Awaitable[ExternalCallbackOutbox]]


async def apply_rejection_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    requires_price: bool,
    now: datetime,
    assignments_for_order: AssignmentsForOrder,
    next_queued_supplier: NextQueuedSupplier,
    queue_callback: QueueCallback | None = None,
) -> ProcurementOrderSupplier | None:
    if requires_price:
        await apply_quote_rejection_to_order(
            session,
            order=order,
            assignment=assignment,
            now=now,
            assignments_for_order=assignments_for_order,
        )
        return None
    return await apply_backend_decision_request_to_order(
        session,
        order=order,
        assignment=assignment,
        event_type="supplier_rejected",
        order_status="supplier_rejected_pending_backend_decision",
        message="供应商已拒单，等待后端判断继续询问当前供应商还是切到下一家。",
        now=now,
        next_queued_supplier=next_queued_supplier,
        queue_callback=queue_callback,
    )


async def apply_quote_rejection_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    now: datetime,
    assignments_for_order: AssignmentsForOrder,
) -> None:
    payload = supplier_quote_payloads.supplier_quote_rejection_record_payload(
        order.payload,
        assignment=assignment,
        now=now,
    )
    quote_results = supplier_quote_payloads.quote_results_from_payload(payload)
    has_published_assignments = False
    if not quote_results:
        await session.flush()
        assignments = await assignments_for_order(session, order.id)
        has_published_assignments = any(item.status == "published" for item in assignments)
    plan = supplier_quote_rejection_plan(
        has_quote_results=bool(quote_results),
        has_published_assignments=has_published_assignments,
    )
    order.status = plan.order_status
    order.payload = supplier_quote_payloads.supplier_quote_rejection_order_payload(
        payload,
        assignment=assignment,
        order_status=plan.order_status,
        needs_backend_decision=plan.needs_backend_decision,
        now=now,
    )
    await session.flush()


async def apply_timeout_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    timeout_minutes: int,
    now: datetime,
    next_queued_supplier: NextQueuedSupplier,
    queue_callback: QueueCallback | None = None,
) -> ProcurementOrderSupplier | None:
    return await apply_backend_decision_request_to_order(
        session,
        order=order,
        assignment=assignment,
        event_type="supplier_reply_timeout",
        order_status="supplier_timeout_pending_backend_decision",
        message=f"供应商超过 {timeout_minutes} 分钟未回复，等待后端判断继续等待还是切到下一家。",
        now=now,
        timeout_minutes=timeout_minutes,
        next_queued_supplier=next_queued_supplier,
        queue_callback=queue_callback,
    )


async def apply_backend_decision_request_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    event_type: str,
    order_status: str,
    message: str,
    now: datetime,
    next_queued_supplier: NextQueuedSupplier,
    queue_callback: QueueCallback | None = None,
    timeout_minutes: int | None = None,
) -> ProcurementOrderSupplier | None:
    _ = order_status
    next_supplier = await next_queued_supplier(session, order.id)
    plan = backend_decision_plan(
        event_type=event_type,
        has_next_supplier=next_supplier is not None,
    )
    settings = get_settings()
    payload = _dict(order.payload)
    payload["backendDecision"] = supplier_order_lifecycle_payloads.backend_decision_payload(
        event_type=event_type,
        decision_status=plan.decision_status,
        message=message,
        assignment=assignment,
        next_supplier=next_supplier,
        timeout_minutes=timeout_minutes,
        now=now,
    )
    payload["backendReturn"] = supplier_order_lifecycle_payloads.backend_return_payload(
        event_type=event_type,
        return_status=plan.return_status,
        message=message,
        assignment=assignment,
        next_supplier=next_supplier,
        now=now,
    )
    if plan.assignment_status is not None:
        assignment.status = plan.assignment_status
    assignment.replied_at = now
    assignment.payload = supplier_order_lifecycle_payloads.assignment_backend_decision_payload(
        assignment.payload,
        event_type=event_type,
        backend_decision=payload["backendDecision"],
    )
    callback = queue_callback or erp_callback_outbox.queue_callback
    await callback(
        session,
        event_type=event_type,
        aggregate_type="procurement_order_supplier",
        aggregate_id=str(assignment.id),
        callback_path=settings.procurement_callback_exception_path,
        payload=supplier_order_lifecycle_payloads.supplier_backend_decision_callback_payload(
            event_type=event_type,
            order=order,
            assignment=assignment,
            next_supplier=next_supplier,
            timeout_minutes=timeout_minutes,
            message=message,
            now=now,
        ),
        now=now,
    )
    if next_supplier is not None:
        next_supplier.status = plan.next_supplier_status or "published"
        next_supplier.published_at = now
        next_supplier.deadline_at = None
        next_supplier.payload = supplier_order_lifecycle_payloads.next_supplier_acceptance_payload(
            next_supplier.payload,
            event_type=event_type,
            previous_assignment=assignment,
        )
        order.status = plan.order_status
        next_assignment = next_supplier
    else:
        await callback(
            session,
            event_type="no_supplier_accepted",
            aggregate_type="procurement_purchase_order",
            aggregate_id=str(order.id),
            callback_path=settings.procurement_callback_exception_path,
            payload=supplier_order_lifecycle_payloads.no_supplier_accepted_callback_payload(
                order=order,
                assignment=assignment,
                now=now,
            ),
            now=now,
        )
        order.status = plan.order_status
        order.closed_at = now
        order.closed_reason = plan.order_closed_reason
        next_assignment = None
    order.payload = payload
    await session.flush()
    return next_assignment


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}
