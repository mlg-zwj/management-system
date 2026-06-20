"""采购相关角色待办队列组合。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_role_queue import purchase_user_queue_items
from backend.app.modules.procurement.adapters.role_queue_policy import (
    procurement_role_queue_kind_aliases,
    procurement_role_queue_role_keys,
)
from backend.app.modules.procurement.adapters.supplier_role_queue import supplier_queue_items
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
        RoleQueueProvider(id="procurement_legacy_and_agent_tasks", load=procurement_role_queue_items)
    )
    _registered = True


async def build_role_queue_summary(
    *,
    role_key: str,
    label: str,
    initial_items: list[RoleQueueTaskItem],
    find_role_resident_session: Any,
    list_purchase_orders: Any,
    supplier_order_query: Any,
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
            "list_purchase_orders": list_purchase_orders,
            "supplier_order_query": supplier_order_query,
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
    find_role_resident_session = context.dependency("find_role_resident_session")
    list_purchase_orders = context.dependency("list_purchase_orders")
    supplier_order_query = context.dependency("supplier_order_query")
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

    if normalized in {"purchase_user", "purchase_manager"}:
        if callable(find_role_resident_session) and callable(list_purchase_orders):
            extend_queue_items(
                items,
                await purchase_user_queue_items(
                    find_role_resident_session=find_role_resident_session,
                    list_purchase_orders=list_purchase_orders,
                )
            )
    elif normalized == "supplier" and supplier_order_query is not None:
        extend_queue_items(
            items,
            await supplier_queue_items(
                list_supplier_orders=lambda: _list_supplier_orders(
                    supplier_order_query=supplier_order_query,
                    current_user=context.current_user,
                    erp_user=context.erp_user,
                ),
            )
        )
    return items


async def _list_supplier_orders(
    *,
    supplier_order_query: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> list[dict[str, Any]]:
    if erp_user is not None and erp_user.is_supplier:
        return await supplier_order_query.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    if current_user is not None and current_user.role == "supplier":
        return await supplier_order_query.list_supplier_orders(auth_user_id=current_user.id)
    return []
