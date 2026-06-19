"""供应商接单成功后的订单、回调和跟单事务副作用。"""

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
from backend.app.modules.procurement.adapters import supplier_acceptance_payloads
from backend.app.modules.procurement.adapters.followup_payloads import (
    followup_task_from_acceptance,
)
from backend.app.modules.procurement.core import (
    supplier_acceptance_sibling_closure_plan,
)
from backend.app.modules.procurement.handlers import erp_callback_outbox

AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
QueueCallback = Callable[..., Awaitable[ExternalCallbackOutbox]]


async def apply_acceptance_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
    assignments_for_order: AssignmentsForOrder,
    queue_callback: QueueCallback | None = None,
    queue_callback_row: bool = True,
) -> None:
    settings = get_settings()
    order.payload = supplier_acceptance_payloads.supplier_order_accepted_order_payload(
        order.payload,
        assignment=assignment,
        reply=reply,
        now=now,
    )
    order.status = "accepted"

    siblings = await assignments_for_order(session, order.id)
    closure_patches = {
        patch.assignment_id: patch
        for patch in supplier_acceptance_sibling_closure_plan(
            accepted_assignment_id=assignment.id,
            siblings=siblings,
        )
    }
    for sibling in siblings:
        patch = closure_patches.get(str(sibling.id))
        if patch is None:
            continue
        sibling.status = patch.status
        sibling.closed_at = now
        sibling.closed_reason = patch.reason
        sibling.payload = supplier_acceptance_payloads.supplier_order_accepted_sibling_payload(
            sibling.payload,
            reason=patch.reason,
            now=now,
        )
    if queue_callback_row:
        callback = queue_callback or erp_callback_outbox.queue_callback
        await callback(
            session,
            event_type="supplier_order_accepted",
            aggregate_type="procurement_order_supplier",
            aggregate_id=str(assignment.id),
            callback_path=settings.procurement_callback_acceptance_path,
            payload=supplier_acceptance_payloads.supplier_order_accepted_callback_payload(
                order=order,
                assignment=assignment,
                reply=reply,
                erp_order_id=supplier_acceptance_payloads.erp_order_id_from_order(order),
                dispatch_id=supplier_acceptance_payloads.dispatch_id_from_assignment(assignment),
                now=now,
            ),
            now=now,
        )
    task = followup_task_from_acceptance(order=order, assignment=assignment, now=now)
    if task is not None:
        session.add(task)
    await session.flush()
