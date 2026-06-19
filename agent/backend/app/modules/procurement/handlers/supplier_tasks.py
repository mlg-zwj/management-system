"""供应商任务投影事件处理。"""

from __future__ import annotations

import json
from typing import Any

from backend.app.modules.procurement.adapters.supplier_task_projection_payloads import (
    supplier_order_to_agent_task,
)
from backend.app.modules.procurement.core.dispatcher import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
)
from backend.app.modules.procurement.core.events import (
    DomainEvent,
    procurement_order_published_event,
    supplier_exception_reported_event,
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_order_shipment_recorded_event,
    supplier_quote_submitted_event,
    supplier_reply_timed_out_event,
)
from backend.app.platform.tasks.schemas import AgentTaskCreate


async def handle_order_published(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    await handle_supplier_order_changed(event, context)


async def handle_supplier_order_changed(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict) or context.agent_tasks is None:
        return
    await upsert_supplier_order_task(context.agent_tasks, assignment)


async def upsert_supplier_agent_tasks(
    *,
    agent_tasks: Any | None,
    assignments: list[dict[str, Any]],
    dispatcher: ProcurementEventDispatcher | None = None,
) -> None:
    """通过采购领域事件把供应商 assignment 投影到 agent_tasks。"""

    if agent_tasks is None:
        return
    dispatcher = dispatcher or default_procurement_event_dispatcher()
    context = ProcurementEventContext(agent_tasks=agent_tasks)
    for assignment in assignments:
        await dispatcher.dispatch(supplier_task_projection_event(assignment), context)


def supplier_task_projection_event(assignment: dict[str, Any]) -> DomainEvent:
    status = str(assignment.get("status") or "").strip().lower()
    if status == "published":
        return procurement_order_published_event(assignment, source="service.procurement_orders")
    if status in {"quoted", "submitted_to_erp"}:
        return supplier_quote_submitted_event(assignment, source="service.procurement_orders")
    if status == "accepted":
        return supplier_order_accepted_event(assignment, source="service.procurement_orders")
    if status == "rejected":
        return supplier_order_rejected_event(assignment, source="service.procurement_orders")
    if status in {"supplier_timeout_pending_backend_decision", "timeout_pending_backend_decision"}:
        return supplier_reply_timed_out_event(assignment, source="service.procurement_orders")
    if status == "exception_reported":
        return supplier_exception_reported_event(assignment, source="service.procurement_orders")
    if status == "delivery_created":
        return supplier_order_shipment_recorded_event(
            assignment,
            shipment_payload=_dict(assignment.get("payload")).get("lastShipment"),
            source="service.procurement_orders",
        )
    return procurement_order_published_event(assignment, source="service.procurement_orders")


async def upsert_supplier_order_task(agent_tasks: Any, assignment: dict[str, Any]) -> None:
    projection = supplier_order_to_agent_task(assignment)
    await agent_tasks.upsert_task_by_source(
        AgentTaskCreate(
            domain=projection.domain,
            task_type=projection.task_type,
            source_system=projection.source_system,
            source_biz_type=projection.source_biz_type,
            source_biz_id=_str_or_none(assignment.get("id")) or projection.source_biz_id,
            role_key=projection.role_key,
            assignee_user_id=projection.assignee_user_id,
            assignee_partner_id=projection.assignee_partner_id,
            status=projection.status,
            priority=projection.priority,
            title=projection.title,
            summary=projection.summary,
            payload=projection.payload,
            correlation_id=projection.correlation_id,
            due_at=projection.due_at,
        ),
        event_type="procurement.event.projected",
    )


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def default_procurement_event_dispatcher() -> ProcurementEventDispatcher:
    from backend.app.modules.procurement import procurement_event_dispatcher

    return procurement_event_dispatcher
