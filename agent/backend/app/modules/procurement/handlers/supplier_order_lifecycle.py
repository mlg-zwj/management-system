"""供应商订单报价、接单、拒单和后端决策状态迁移。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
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
    supplier_acceptance_payloads,
    supplier_quote_payloads,
)
from backend.app.modules.procurement.adapters.followup_payloads import (
    followup_task_from_acceptance,
    supplier_reply_with_order_delivery,
)
from backend.app.modules.procurement.core import (
    assignment_requires_price,
    ensure_assignment_can_reply,
    supplier_acceptance_sibling_closure_plan,
)
from backend.app.modules.procurement.core.supplier_order_reply_plan import (
    supplier_order_reply_plan,
)
from backend.app.modules.procurement.handlers import erp_callback_outbox

UTC = timezone.utc
AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
QueueCallback = Callable[..., Awaitable[ExternalCallbackOutbox]]
AssignmentIdentityMatcher = Callable[..., Awaitable[bool]]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]
QuoteReplyApplier = Callable[..., Awaitable[None]]
AcceptanceApplier = Callable[..., Awaitable[None]]
RejectionApplier = Callable[..., Awaitable[ProcurementOrderSupplier | None]]


@dataclass(slots=True)
class SupplierReplyTransactionResult:
    result: dict[str, Any] | None
    supplier_task_payloads: list[dict[str, Any]]


async def record_supplier_reply_transaction(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    reply: dict[str, Any],
    assignment_matches_supplier_identity: AssignmentIdentityMatcher,
    order_supplier_payload: OrderSupplierPayload,
    apply_quote_reply_to_order: QuoteReplyApplier,
    apply_acceptance_to_order: AcceptanceApplier,
    apply_rejection_to_order: RejectionApplier,
    queue_acceptance_callback: bool = True,
) -> SupplierReplyTransactionResult:
    async with session_factory() as session:
        assignment = await session.get(
            ProcurementOrderSupplier,
            UUID(str(order_supplier_id)),
        )
        if assignment is None:
            return SupplierReplyTransactionResult(result=None, supplier_task_payloads=[])
        if not await assignment_matches_supplier_identity(
            session,
            assignment,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
        ):
            return SupplierReplyTransactionResult(result=None, supplier_task_payloads=[])
        order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
        if order is None:
            return SupplierReplyTransactionResult(result=None, supplier_task_payloads=[])

        now = datetime.now(UTC)
        ensure_assignment_can_reply(order, assignment)
        reply = dict(reply)
        requires_price = assignment_requires_price(assignment)
        plan = supplier_order_reply_plan(reply=reply, requires_price=requires_price)
        if plan.enrich_reply_delivery:
            reply = supplier_reply_with_order_delivery(
                order=order,
                assignment=assignment,
                reply=reply,
            )

        assignment.reply = reply
        next_assignment: ProcurementOrderSupplier | None = None
        assignment.status = plan.assignment_status
        if plan.action == "quote_reply":
            assignment.payload = supplier_quote_payloads.supplier_assignment_quote_payload(
                assignment.payload,
                reply=reply,
                quoted_at=now,
            )
            await apply_quote_reply_to_order(
                session,
                order=order,
                assignment=assignment,
                reply=reply,
                now=now,
            )
        elif plan.action == "acceptance":
            await apply_acceptance_to_order(
                session,
                order=order,
                assignment=assignment,
                reply=reply,
                now=now,
                queue_callback_row=queue_acceptance_callback,
            )
        else:
            next_assignment = await apply_rejection_to_order(
                session,
                order=order,
                assignment=assignment,
                requires_price=plan.requires_price,
                now=now,
            )

        assignment.replied_at = now
        await session.commit()
        await session.refresh(assignment)
        await session.refresh(order)
        result = order_supplier_payload(assignment, order)
        if next_assignment is not None:
            await session.refresh(next_assignment)
            result["nextAssignment"] = order_supplier_payload(next_assignment, order)
        supplier_task_payloads = [result]
        if isinstance(result.get("nextAssignment"), dict):
            supplier_task_payloads.append(result["nextAssignment"])
        return SupplierReplyTransactionResult(
            result=result,
            supplier_task_payloads=supplier_task_payloads,
        )


async def apply_quote_reply_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
) -> None:
    order.payload = supplier_quote_payloads.supplier_quote_reply_order_payload(
        order.payload,
        assignment=assignment,
        reply=reply,
        now=now,
    )
    order.status = "awaiting_backend_order"
    await session.flush()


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
                erp_order_id=erp_order_id_from_order(order),
                dispatch_id=dispatch_id_from_assignment(assignment),
                now=now,
            ),
            now=now,
        )
    task = followup_task_from_acceptance(order=order, assignment=assignment, now=now)
    if task is not None:
        session.add(task)
    await session.flush()


def erp_order_id_from_order(order: ProcurementPurchaseOrder) -> int | None:
    payload = _dict(order.payload)
    for value in (
        payload.get("erpOrderId"),
        payload.get("purchaseOrderErpId"),
        order.external_order_id,
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def dispatch_id_from_assignment(assignment: ProcurementOrderSupplier) -> int | None:
    payload = _dict(assignment.payload)
    for value in (
        payload.get("dispatchId"),
        payload.get("erpDispatchId"),
        payload.get("orderSupplierId"),
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _int_or_none(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
