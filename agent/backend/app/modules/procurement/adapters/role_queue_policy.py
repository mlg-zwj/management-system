"""采购角色待办队列的角色和任务类型策略。"""

from __future__ import annotations

from collections.abc import Mapping

PROCUREMENT_TASK_KIND_ALIASES = {
    "procurement_intake": "buyer_procurement_task",
    "supplier_order_response": "supplier_order",
}


def procurement_role_queue_kind_aliases() -> Mapping[str, str]:
    return PROCUREMENT_TASK_KIND_ALIASES


def procurement_role_queue_role_keys(role_key: str) -> tuple[str, ...]:
    normalized = role_key.strip().lower()
    if normalized == "purchase_manager":
        return ("purchase_manager", "purchase_user")
    if normalized:
        return (normalized,)
    return ()
