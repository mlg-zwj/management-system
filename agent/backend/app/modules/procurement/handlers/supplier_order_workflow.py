"""供应商订单动作 workflow facade。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload,
)
from backend.app.modules.procurement.handlers import (
    order_lifecycle_facade,
    order_repository,
    supplier_order_exception_lifecycle,
    supplier_order_lifecycle,
    supplier_order_shipment_lifecycle,
    supplier_arrival_workflow,
    supplier_registry,
    supplier_tasks,
)
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.platform.workflows.service import WorkflowService

UpsertSupplierAgentTasks = Callable[[list[dict[str, Any]]], Awaitable[None]]


@dataclass(slots=True)
class SupplierOrderWorkflow:
    session_factory: Callable[[], AsyncSession]
    agent_tasks: AgentTaskService | None = None
    workflows: WorkflowService | None = None

    async def record_supplier_reply(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        reply: dict[str, Any],
        queue_acceptance_callback: bool = True,
    ) -> dict[str, Any] | None:
        return await record_supplier_reply(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            reply=reply,
            queue_acceptance_callback=queue_acceptance_callback,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
        )

    async def report_supplier_exception(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        return await report_supplier_exception(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            payload=payload,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
        )

    async def record_supplier_shipment(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        shipment: dict[str, Any],
    ) -> dict[str, Any] | None:
        return await record_supplier_shipment(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            shipment=shipment,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
            arrival_workflows=self.workflows,
        )

    async def _upsert_supplier_agent_tasks(self, assignments: list[dict[str, Any]]) -> None:
        await supplier_tasks.upsert_supplier_agent_tasks(
            agent_tasks=self.agent_tasks,
            assignments=assignments,
        )


async def record_supplier_reply(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    reply: dict[str, Any],
    upsert_supplier_agent_tasks: UpsertSupplierAgentTasks,
    queue_acceptance_callback: bool = True,
    assignment_matches_supplier_identity: Callable[..., Awaitable[bool]] = (
        supplier_registry.assignment_matches_supplier_identity
    ),
    order_supplier_payload_fn: Callable[..., dict[str, Any]] = order_supplier_payload,
    apply_quote_reply_to_order: Callable[..., Any] = supplier_order_lifecycle.apply_quote_reply_to_order,
    apply_acceptance_to_order_fn: Callable[..., Awaitable[None]] | None = None,
    apply_rejection_to_order_fn: Callable[
        ...,
        Awaitable[ProcurementOrderSupplier | None],
    ] | None = None,
) -> dict[str, Any] | None:
    transaction = await supplier_order_lifecycle.record_supplier_reply_transaction(
        session_factory,
        order_supplier_id=order_supplier_id,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
        reply=reply,
        assignment_matches_supplier_identity=assignment_matches_supplier_identity,
        order_supplier_payload=order_supplier_payload_fn,
        apply_quote_reply_to_order=apply_quote_reply_to_order,
        apply_acceptance_to_order=apply_acceptance_to_order_fn or apply_acceptance_to_order,
        apply_rejection_to_order=apply_rejection_to_order_fn or apply_rejection_to_order,
        queue_acceptance_callback=queue_acceptance_callback,
    )
    await upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
    return transaction.result


async def report_supplier_exception(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    payload: dict[str, Any],
    upsert_supplier_agent_tasks: UpsertSupplierAgentTasks,
    assignment_matches_supplier_identity: Callable[..., Awaitable[bool]] = (
        supplier_registry.assignment_matches_supplier_identity
    ),
    order_supplier_payload_fn: Callable[..., dict[str, Any]] = order_supplier_payload,
) -> dict[str, Any] | None:
    transaction = await supplier_order_exception_lifecycle.record_supplier_exception_transaction(
        session_factory,
        order_supplier_id=order_supplier_id,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
        payload=payload,
        assignment_matches_supplier_identity=assignment_matches_supplier_identity,
        order_supplier_payload=order_supplier_payload_fn,
    )
    await upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
    return transaction.result


async def record_supplier_shipment(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    shipment: dict[str, Any],
    upsert_supplier_agent_tasks: UpsertSupplierAgentTasks,
    assignment_matches_supplier_identity: Callable[..., Awaitable[bool]] = (
        supplier_registry.assignment_matches_supplier_identity
    ),
    order_supplier_payload_fn: Callable[..., dict[str, Any]] = order_supplier_payload,
    arrival_workflows: WorkflowService | None = None,
) -> dict[str, Any] | None:
    transaction = await supplier_order_shipment_lifecycle.record_supplier_shipment_transaction(
        session_factory,
        order_supplier_id=order_supplier_id,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
        shipment=shipment,
        assignment_matches_supplier_identity=assignment_matches_supplier_identity,
        order_supplier_payload=order_supplier_payload_fn,
    )
    await upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
    await supplier_arrival_workflow.ensure_supplier_shipment_arrival_workflow(
        workflows=arrival_workflows,
        order=transaction.result,
        shipment=shipment,
        supplier_partner_id=supplier_external_id,
    )
    return transaction.result


async def apply_acceptance_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
    assignments_for_order: order_repository.AssignmentsForOrder = order_repository.assignments_for_order,
    queue_callback_row: bool = True,
) -> None:
    await order_lifecycle_facade.apply_acceptance_to_order(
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
    assignments_for_order: order_repository.AssignmentsForOrder = order_repository.assignments_for_order,
    next_queued_supplier: order_repository.NextQueuedSupplier = order_repository.next_queued_supplier,
) -> ProcurementOrderSupplier | None:
    return await order_lifecycle_facade.apply_rejection_to_order(
        session,
        order=order,
        assignment=assignment,
        requires_price=requires_price,
        now=now,
        assignments_for_order=assignments_for_order,
        next_queued_supplier=next_queued_supplier,
    )


apply_quote_reply_to_order = supplier_order_lifecycle.apply_quote_reply_to_order
