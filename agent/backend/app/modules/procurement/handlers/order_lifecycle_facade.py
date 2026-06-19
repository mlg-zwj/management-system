"""采购订单生命周期 handler 的默认注入 facade。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.handlers import (
    buyer_quote_enrichment,
    buyer_quote_submission,
    order_repository,
    supplier_order_acceptance_lifecycle,
    supplier_order_backend_decision_lifecycle,
    supplier_order_lifecycle,
)


async def submit_quote_results_to_erp(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    now: datetime,
    auto_submitted: bool,
    assignments_for_order: order_repository.AssignmentsForOrder,
    queue_callback: bool = True,
    erp_action_result: dict[str, Any] | None = None,
    award_action_result: dict[str, Any] | None = None,
    quote_results_override: list[dict[str, Any]] | None = None,
) -> bool:
    return await buyer_quote_submission.submit_quote_results_to_erp(
        session,
        order=order,
        now=now,
        auto_submitted=auto_submitted,
        assignments_for_order=assignments_for_order,
        queue_callback_row=queue_callback,
        erp_action_result=erp_action_result,
        award_action_result=award_action_result,
        quote_results_override=quote_results_override,
    )

async def enriched_quote_results(
    session: AsyncSession,
    *,
    quote_results: list[dict[str, Any]],
    assignments: list[ProcurementOrderSupplier],
) -> list[dict[str, Any]]:
    return await buyer_quote_enrichment.enriched_quote_results(
        session,
        quote_results=quote_results,
        assignments=assignments,
    )

async def apply_acceptance_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
    assignments_for_order: order_repository.AssignmentsForOrder,
    queue_callback_row: bool = True,
) -> None:
    await supplier_order_acceptance_lifecycle.apply_acceptance_to_order(
        session,
        order=order,
        assignment=assignment,
        reply=reply,
        now=now,
        assignments_for_order=assignments_for_order,
        queue_callback_row=queue_callback_row,
    )


async def apply_rejection_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    requires_price: bool,
    now: datetime,
    assignments_for_order: order_repository.AssignmentsForOrder,
    next_queued_supplier: order_repository.NextQueuedSupplier,
) -> ProcurementOrderSupplier | None:
    return await supplier_order_backend_decision_lifecycle.apply_rejection_to_order(
        session,
        order=order,
        assignment=assignment,
        requires_price=requires_price,
        now=now,
        assignments_for_order=assignments_for_order,
        next_queued_supplier=next_queued_supplier,
    )
