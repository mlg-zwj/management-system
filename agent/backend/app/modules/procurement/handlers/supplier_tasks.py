"""供应商任务投影事件处理。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent
from backend.app.platform.tasks.adapters.procurement import supplier_order_to_agent_task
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

