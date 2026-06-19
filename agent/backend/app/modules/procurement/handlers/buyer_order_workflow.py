"""采购员订单推进 workflow facade。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings
from backend.app.db.models import ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import erp_procurement_actions
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload,
    purchase_order_payload,
)
from backend.app.modules.procurement.handlers import (
    buyer_quote_award,
    external_order_projection,
    order_lifecycle_facade,
    order_queries,
    order_repository,
    supplier_registry,
    supplier_tasks,
)
from backend.app.platform.tasks.service import AgentTaskService

AwardExternalProcurementOrder = Callable[..., Awaitable[dict[str, Any] | None]]
DEFAULT_REPLY_TIMEOUT_MINUTES = 30


@dataclass(slots=True)
class BuyerOrderWorkflow:
    session_factory: Callable[[], AsyncSession]
    agent_tasks: AgentTaskService | None = None
    default_reply_timeout_minutes: int = DEFAULT_REPLY_TIMEOUT_MINUTES

    async def list_purchase_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        return await list_purchase_orders(
            self.session_factory,
            erp_token=erp_token,
            settings=settings,
        )

    async def submit_quotes_to_erp(
        self,
        purchase_order_id: str | UUID,
        *,
        erp_token: str | None = None,
        direct_award: bool = False,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        return await submit_purchase_order_quotes(
            self.session_factory,
            purchase_order_id,
            erp_token=erp_token,
            direct_award=direct_award,
            settings=settings,
            default_reply_timeout_minutes=self.default_reply_timeout_minutes,
            award_external_procurement_order=self.award_external_procurement_order,
        )

    async def award_external_procurement_order(
        self,
        order_id: str | UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        transaction = await external_order_projection.award_external_procurement_order(
            self.session_factory,
            order_id,
            payload,
            default_reply_timeout_minutes=self.default_reply_timeout_minutes,
            dependencies=external_order_projection.default_external_order_projection_dependencies(
                get_order_by_request_key=order_repository.get_order_by_request_key,
                assignments_for_order=order_repository.assignments_for_order,
                ensure_supplier_from_external=supplier_registry.ensure_supplier_from_external,
            ),
        )
        await self._upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
        return transaction.result

    async def _upsert_supplier_agent_tasks(self, assignments: list[dict[str, Any]]) -> None:
        from backend.app.modules.procurement import procurement_event_dispatcher

        await supplier_tasks.upsert_supplier_agent_tasks(
            agent_tasks=self.agent_tasks,
            assignments=assignments,
            dispatcher=procurement_event_dispatcher,
        )


async def list_purchase_orders(
    session_factory: Callable[[], AsyncSession],
    *,
    erp_token: str | None = None,
    settings: Settings | None = None,
    assignments_for_order: order_repository.AssignmentsForOrder = (
        order_repository.assignments_for_order
    ),
    purchase_order_payload_fn: order_queries.PurchaseOrderPayload = purchase_order_payload,
    order_supplier_payload_fn: order_queries.OrderSupplierPayload = order_supplier_payload,
) -> list[dict[str, Any]]:
    return await order_queries.list_purchase_orders(
        session_factory,
        erp_token=erp_token,
        settings=settings,
        assignments_for_order=assignments_for_order,
        purchase_order_payload=purchase_order_payload_fn,
        order_supplier_payload=order_supplier_payload_fn,
    )


async def submit_purchase_order_quotes(
    session_factory: Callable[[], AsyncSession],
    purchase_order_id: str | UUID,
    *,
    erp_token: str | None,
    direct_award: bool,
    settings: Settings | None,
    default_reply_timeout_minutes: int,
    award_external_procurement_order: AwardExternalProcurementOrder,
    assignments_for_order: buyer_quote_award.AssignmentsForOrder = (
        order_repository.assignments_for_order
    ),
    enriched_quote_results_fn: buyer_quote_award.EnrichedQuoteResults = (
        order_lifecycle_facade.enriched_quote_results
    ),
    submit_quote_results_to_erp_fn: buyer_quote_award.SubmitQuoteResultsToErp | None = None,
    call_erp_procurement_action_fn: buyer_quote_award.CallErpProcurementAction = (
        erp_procurement_actions.call_erp_procurement_action
    ),
    purchase_order_payload_fn: buyer_quote_award.PurchaseOrderPayload = purchase_order_payload,
    order_supplier_payload_fn: buyer_quote_award.OrderSupplierPayload = order_supplier_payload,
) -> dict[str, Any] | None:
    return await buyer_quote_award.submit_quotes_to_erp(
        session_factory,
        purchase_order_id,
        erp_token=erp_token,
        direct_award=direct_award,
        settings=settings,
        default_reply_timeout_minutes=default_reply_timeout_minutes,
        assignments_for_order=assignments_for_order,
        enriched_quote_results=enriched_quote_results_fn,
        submit_quote_results_to_erp=submit_quote_results_to_erp_fn
        or submit_quote_results_to_erp,
        call_erp_procurement_action=call_erp_procurement_action_fn,
        award_external_procurement_order=award_external_procurement_order,
        purchase_order_payload=purchase_order_payload_fn,
        order_supplier_payload=order_supplier_payload_fn,
    )


async def submit_quote_results_to_erp(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    now: datetime,
    auto_submitted: bool,
    assignments_for_order: order_repository.AssignmentsForOrder = (
        order_repository.assignments_for_order
    ),
    queue_callback: bool = True,
    erp_action_result: dict[str, Any] | None = None,
    award_action_result: dict[str, Any] | None = None,
    quote_results_override: list[dict[str, Any]] | None = None,
) -> bool:
    return await order_lifecycle_facade.submit_quote_results_to_erp(
        session,
        order=order,
        now=now,
        auto_submitted=auto_submitted,
        assignments_for_order=assignments_for_order,
        queue_callback=queue_callback,
        erp_action_result=erp_action_result,
        award_action_result=award_action_result,
        quote_results_override=quote_results_override,
    )


enriched_quote_results = order_lifecycle_facade.enriched_quote_results
call_erp_procurement_action = erp_procurement_actions.call_erp_procurement_action
