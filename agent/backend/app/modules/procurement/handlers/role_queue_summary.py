"""采购相关角色待办队列组合。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.role_queue_policy import (
    procurement_role_queue_kind_aliases,
    procurement_role_queue_role_keys,
)
from backend.app.platform.tasks.access import task_access_context
from backend.app.platform.tasks.role_queue import (
    RoleQueueTaskItem,
    extend_queue_items,
    role_queue_items_from_agent_tasks,
)
from backend.app.platform.tasks.role_queue_registry import (
    RoleQueueLoadContext,
    RoleQueueProvider,
    RoleQueueSummary,
    role_queue_registry,
)
from backend.app.platform.tasks.service import AgentTaskService

_registered = False


def register_procurement_role_queue_provider() -> None:
    global _registered
    if _registered:
        return
    role_queue_registry.register(
        RoleQueueProvider(id="procurement_agent_tasks", load=procurement_role_queue_items)
    )
    _registered = True


async def build_role_queue_summary(
    *,
    role_key: str,
    label: str,
    initial_items: list[RoleQueueTaskItem],
    find_role_resident_session: Any,
    agent_tasks: AgentTaskService,
    current_user: Any | None,
    erp_user: Any | None,
) -> RoleQueueSummary:
    """合并旧 resident 队列、采购/供应商兼容队列和统一 AgentTask。"""

    items = list(initial_items)
    context = RoleQueueLoadContext(
        role_key=role_key.strip().lower(),
        label=label,
        dependencies={
            "find_role_resident_session": find_role_resident_session,
            "agent_tasks": agent_tasks,
        },
        current_user=current_user,
        erp_user=erp_user,
    )
    extend_queue_items(items, await procurement_role_queue_items(context))
    return RoleQueueSummary(role_key=context.role_key, label=label, items=items)


async def procurement_role_queue_items(context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
    normalized = context.role_key.strip().lower()
    items: list[RoleQueueTaskItem] = []
    agent_tasks = context.dependency("agent_tasks")
    access = task_access_context(current_user=context.current_user, erp_user=context.erp_user)
    if access is not None and agent_tasks is not None:
        extend_queue_items(
            items,
            await role_queue_items_from_agent_tasks(
                service=agent_tasks,
                access=access,
                role_keys=procurement_role_queue_role_keys(normalized),
                kind_aliases=procurement_role_queue_kind_aliases(),
            ),
        )
    return items
