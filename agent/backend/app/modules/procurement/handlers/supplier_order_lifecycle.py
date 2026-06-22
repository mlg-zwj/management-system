"""供应商订单报价、接单、拒单和后端决策状态迁移。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters import (
    supplier_quote_payloads,
)
from backend.app.modules.procurement.adapters.followup_payloads import (
    supplier_reply_with_order_delivery,
)
from backend.app.modules.procurement.core import (
    assignment_requires_price,
    ensure_assignment_can_reply,
)
from backend.app.modules.procurement.core.supplier_order_reply_plan import (
    supplier_order_reply_plan,
)

UTC = timezone.utc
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
