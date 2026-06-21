"""采购跟单维护任务编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import get_settings
from backend.app.db.models import (
    ExternalCallbackOutbox,
    ProcurementFollowupTask,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters.followup_payloads import (
    followup_task_from_acceptance,
)
from backend.app.modules.procurement.handlers import erp_callback_outbox

UTC = timezone.utc
FollowupTaskForAssignment = Callable[
    [AsyncSession, UUID],
    Awaitable[ProcurementFollowupTask | None],
]
QueueCallback = Callable[..., Awaitable[ExternalCallbackOutbox]]


async def ensure_followup_tasks_for_accepted_orders(
    session_factory: Callable[[], AsyncSession],
    *,
    followup_task_for_assignment: FollowupTaskForAssignment | None = None,
) -> int:
    now = datetime.now(UTC)
    created = 0
    find_existing = followup_task_for_assignment or find_followup_task_for_assignment
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .where(ProcurementOrderSupplier.status == "accepted")
        )
        for assignment, order in result.all():
            existing = await find_existing(session, assignment.id)
            if existing is not None:
                continue
            task = followup_task_from_acceptance(
                order=order,
                assignment=assignment,
                now=now,
            )
            if task is None:
                continue
            session.add(task)
            created += 1
        await session.commit()
    return created


async def find_followup_task_for_assignment(
    session: AsyncSession,
    assignment_id: UUID,
) -> ProcurementFollowupTask | None:
    result = await session.execute(
        select(ProcurementFollowupTask).where(
            ProcurementFollowupTask.order_supplier_id == assignment_id,
            ProcurementFollowupTask.status.in_({"pending", "exception_pending_erp"}),
        )
    )
    return result.scalar_one_or_none()


async def process_due_followup_tasks(
    session_factory: Callable[[], AsyncSession],
    *,
    queue_callback: QueueCallback | None = None,
) -> int:
    now = datetime.now(UTC)
    settings = get_settings()
    processed = 0
    callback = queue_callback or erp_callback_outbox.queue_callback
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementFollowupTask).where(
                ProcurementFollowupTask.status == "pending",
                ProcurementFollowupTask.due_at <= now,
            )
        )
        for task in result.scalars().all():
            event_type = "followup_due"
            delivery_date = _date_or_none(task.delivery_date)
            overdue = delivery_date is not None and delivery_date < now.date()
            if overdue:
                event_type = "followup_exception"
                task.status = "exception_pending_erp"
            else:
                cadence = max(task.cadence_hours, 1)
                task.due_at = now + timedelta(hours=cadence)
                task.next_poll_at = task.due_at
            await callback(
                session,
                event_type=event_type,
                aggregate_type="procurement_followup_task",
                aggregate_id=str(task.id),
                callback_path=(
                    settings.procurement_callback_exception_path
                    if overdue
                    else settings.procurement_callback_followup_path
                ),
                payload={
                    "eventType": event_type,
                    "taskId": str(task.id),
                    "purchaseOrderId": str(task.purchase_order_id),
                    "orderSupplierId": str(task.order_supplier_id),
                    "externalOrderId": task.external_order_id,
                    "deliveryDate": task.delivery_date,
                    "dueAt": now.isoformat(),
                    "payload": task.payload,
                },
                now=now,
            )
            processed += 1
        await session.commit()
    return processed


def _date_or_none(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value.strip():
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError:
            return None
    return None
