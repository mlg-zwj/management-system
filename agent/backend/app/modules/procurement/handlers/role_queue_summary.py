"""采购相关角色待办队列组合。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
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
from backend.app.platform.tasks.service import AgentTaskService

FindRoleResidentSession = Callable[[str], Awaitable[Any | None]]
ListPurchaseOrders = Callable[[], Awaitable[list[dict[str, Any]]]]


@dataclass(frozen=True, slots=True)
class RoleQueueSummary:
    role_key: str
    label: str
    items: list[RoleQueueTaskItem]

    @property
    def pending_count(self) -> int:
        return len(self.items)

    @property
    def has_pending(self) -> bool:
        return bool(self.items)


async def build_role_queue_summary(
    *,
    role_key: str,
    label: str,
    initial_items: list[RoleQueueTaskItem],
    find_role_resident_session: FindRoleResidentSession,
    list_purchase_orders: ListPurchaseOrders,
    supplier_order_query: Any,
    agent_tasks: AgentTaskService,
    current_user: Any | None,
    erp_user: Any | None,
) -> RoleQueueSummary:
    """合并旧 resident 队列、采购/供应商兼容队列和统一 AgentTask。"""

    normalized = role_key.strip().lower()
    items = list(initial_items)
    if normalized in {"purchase_user", "purchase_manager"}:
        items.extend(
            await purchase_user_queue_items(
                find_role_resident_session=find_role_resident_session,
                list_purchase_orders=list_purchase_orders,
            )
        )
    elif normalized == "supplier":
        items.extend(
            await supplier_queue_items(
                list_supplier_orders=lambda: _list_supplier_orders(
                    supplier_order_query=supplier_order_query,
                    current_user=current_user,
                    erp_user=erp_user,
                ),
            )
        )

    access = task_access_context(current_user=current_user, erp_user=erp_user)
    if access is not None:
        extend_queue_items(
            items,
            await role_queue_items_from_agent_tasks(
                service=agent_tasks,
                access=access,
                role_keys=procurement_role_queue_role_keys(normalized),
                kind_aliases=procurement_role_queue_kind_aliases(),
            ),
        )
    return RoleQueueSummary(role_key=normalized, label=label, items=items)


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
