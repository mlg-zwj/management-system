"""采购后台维护 workflow facade。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters.purchase_order_payloads import purchase_order_payload
from backend.app.modules.procurement.handlers import (
    erp_callback_outbox,
    followup_tasks,
    maintenance_tick,
    order_lifecycle_facade,
    order_repository,
    quote_expiry,
)

SubmitPurchaseOrderQuotes = Callable[..., Awaitable[dict[str, Any] | None]]


@dataclass(slots=True)
class ProcurementMaintenanceWorkflow:
    session_factory: Callable[[], AsyncSession]
    submit_purchase_order_quotes: SubmitPurchaseOrderQuotes

    async def run_maintenance_tick(
        self,
        settings: Settings | None = None,
        *,
        erp_token: str | None = None,
    ) -> dict[str, int]:
        return await run_maintenance_tick(
            settings=settings,
            erp_token=erp_token,
            expire_due_quote_orders=self.expire_due_quote_orders,
            ensure_followup_tasks_for_accepted_orders=(
                self.ensure_followup_tasks_for_accepted_orders
            ),
            process_due_followup_tasks=self.process_due_followup_tasks,
            dispatch_pending_callbacks=self.dispatch_pending_callbacks,
        )

    async def expire_due_quote_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        return await expire_due_quote_orders(
            self.session_factory,
            erp_token=erp_token,
            settings=settings,
            submit_purchase_order_quotes=self.submit_purchase_order_quotes,
        )

    async def ensure_followup_tasks_for_accepted_orders(self) -> int:
        return await ensure_followup_tasks_for_accepted_orders(self.session_factory)

    async def process_due_followup_tasks(self) -> int:
        return await process_due_followup_tasks(self.session_factory)

    async def dispatch_pending_callbacks(self, settings: Settings) -> dict[str, int]:
        return await dispatch_pending_callbacks(self.session_factory, settings)


async def run_maintenance_tick(
    *,
    settings: Settings | None,
    erp_token: str | None,
    expire_due_quote_orders: Callable[..., Awaitable[list[dict[str, Any]]]],
    ensure_followup_tasks_for_accepted_orders: Callable[[], Awaitable[int]],
    process_due_followup_tasks: Callable[[], Awaitable[int]],
    dispatch_pending_callbacks: Callable[[Settings], Awaitable[dict[str, int]]],
) -> dict[str, int]:
    runtime_settings = settings or get_settings()
    return await maintenance_tick.run_maintenance_tick(
        settings=runtime_settings,
        erp_token=erp_token,
        expire_due_quote_orders=expire_due_quote_orders,
        ensure_followup_tasks_for_accepted_orders=ensure_followup_tasks_for_accepted_orders,
        process_due_followup_tasks=process_due_followup_tasks,
        dispatch_pending_callbacks=dispatch_pending_callbacks,
    )


async def expire_due_quote_orders(
    session_factory: Callable[[], AsyncSession],
    *,
    erp_token: str | None,
    settings: Settings | None,
    submit_purchase_order_quotes: SubmitPurchaseOrderQuotes,
    assignments_for_order: quote_expiry.AssignmentsForOrder = (
        order_repository.assignments_for_order
    ),
    submit_quote_results_to_erp_fn: quote_expiry.SubmitQuoteResultsToErp | None = None,
    purchase_order_payload_fn: quote_expiry.PurchaseOrderPayload = purchase_order_payload,
) -> list[dict[str, Any]]:
    runtime_settings = settings or get_settings()
    return await quote_expiry.expire_due_quote_orders(
        session_factory,
        erp_token=erp_token,
        settings=runtime_settings,
        assignments_for_order=assignments_for_order,
        submit_quote_results_to_erp=submit_quote_results_to_erp_fn
        or order_lifecycle_facade.submit_quote_results_to_erp,
        submit_quotes_to_erp=submit_purchase_order_quotes,
        purchase_order_payload=purchase_order_payload_fn,
    )


async def ensure_followup_tasks_for_accepted_orders(
    session_factory: Callable[[], AsyncSession],
) -> int:
    return await followup_tasks.ensure_followup_tasks_for_accepted_orders(session_factory)


async def process_due_followup_tasks(session_factory: Callable[[], AsyncSession]) -> int:
    return await followup_tasks.process_due_followup_tasks(session_factory)


async def dispatch_pending_callbacks(
    session_factory: Callable[[], AsyncSession],
    settings: Settings,
) -> dict[str, int]:
    return await erp_callback_outbox.dispatch_pending_callbacks(session_factory, settings)
