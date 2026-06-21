"""供应商报价拒绝后的订单状态事务。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import supplier_quote_payloads
from backend.app.modules.procurement.core.supplier_quote_rejection_plan import (
    supplier_quote_rejection_plan,
)

AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]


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
