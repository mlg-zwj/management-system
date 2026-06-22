"""采购员旧队列和报价通知到角色待办的兼容投影。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from backend.app.modules.procurement.adapters.buyer_quote_notifications import (
    buyer_quote_notifications_from_order,
    is_actionable_buyer_quote_notification,
)
from backend.app.modules.procurement.core import buyer_task_status, is_buyer_visible_task
from backend.app.platform.tasks.role_queue import RoleQueueTaskItem

FindRoleResidentSession = Callable[[str], Awaitable[Any | None]]
ListPurchaseOrders = Callable[[], Awaitable[list[dict[str, Any]]]]


async def purchase_user_queue_items(
    *,
    find_role_resident_session: FindRoleResidentSession,
    list_purchase_orders: ListPurchaseOrders,
) -> list[RoleQueueTaskItem]:
    """兼容旧采购员 resident state 和采购报价通知的队列投影。"""

    items: list[RoleQueueTaskItem] = []
    snapshot = await find_role_resident_session("purchase_user")
    state = getattr(snapshot, "state", None)
    if isinstance(state, dict):
        for task in _list_dict_records(state.get("buyer_procurement_tasks")):
            if _is_visible_buyer_procurement_task(task):
                title = _first_non_empty_str(task, "requestNo", "orderNo", "title") or "待拆单任务"
                detail_count = _record_list_len(task.get("details"))
                status_label = _buyer_task_status_label(task)
                items.append(
                    RoleQueueTaskItem(
                        id=_first_non_empty_str(task, "id"),
                        kind="buyer_procurement_task",
                        title=f"{status_label}：{title}",
                        subtitle=f"{detail_count} 条明细" if detail_count else None,
                        dedupe_key=_buyer_task_dedupe_key(task),
                    )
                )

    for order in await list_purchase_orders():
        for notification in buyer_quote_notifications_from_order(order):
            if not is_actionable_buyer_quote_notification(notification):
                continue
            order_no = _first_non_empty_str(notification, "orderNo", "requestNo") or "当前订单"
            supplier_name = _first_non_empty_str(notification, "supplierName", "supplierCode") or "供应商"
            items.append(
                RoleQueueTaskItem(
                    id=_first_non_empty_str(notification, "id"),
                    kind="buyer_quote_notification",
                    title=f"报价确认：{order_no}",
                    subtitle=f"{supplier_name} 已提交报价",
                    dedupe_key=_first_non_empty_str(notification, "id"),
                )
            )
    return items


def _buyer_task_dedupe_key(task: Mapping[str, Any]) -> str | None:
    return _first_non_empty_str(
        task,
        "requestKey",
        "externalRequestId",
        "requestNo",
        "orderNo",
        "externalOrderId",
        "id",
    )


def _list_dict_records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _record_list_len(value: Any) -> int:
    return len(value) if isinstance(value, list) else 0


def _first_non_empty_str(source: Any, *keys: str) -> str | None:
    if not isinstance(source, Mapping):
        return None
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _is_visible_buyer_procurement_task(task: dict[str, Any]) -> bool:
    return is_buyer_visible_task(task)


def _buyer_task_status_label(task: dict[str, Any]) -> str:
    status = buyer_task_status(task)
    if status == "pending_split":
        return "待拆单"
    if status in {"pending_inquiry", "inquiry_published"}:
        return "待询价"
    if status == "pending_order":
        return "待决策"
    if status == "exception_pending":
        return "采购异常"
    return "采购待办"
