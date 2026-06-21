"""供应商旧订单到角色待办的兼容投影。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from backend.app.platform.tasks.role_queue import RoleQueueTaskItem

ListSupplierOrders = Callable[[], Awaitable[list[dict[str, Any]]]]


async def supplier_queue_items(
    *,
    list_supplier_orders: ListSupplierOrders,
) -> list[RoleQueueTaskItem]:
    """兼容旧供应商订单查询的队列投影。"""

    items: list[RoleQueueTaskItem] = []
    for order in await list_supplier_orders():
        if not is_actionable_supplier_order(order):
            continue
        payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        parent_order = order.get("order") if isinstance(order.get("order"), dict) else {}
        order_no = (
            _first_non_empty_str(payload, "orderNo")
            or _first_non_empty_str(parent_order, "orderNo", "requestNo")
            or "当前订单"
        )
        requires_price = payload.get("requiresPrice") is not False
        items.append(
            RoleQueueTaskItem(
                id=_first_non_empty_str(order, "id"),
                kind="supplier_order",
                title=f"{'报价' if requires_price else '接单'}：{order_no}",
                subtitle=_supplier_order_queue_hint(str(order.get("status") or ""), requires_price),
                dedupe_key=_first_non_empty_str(order, "id"),
            )
        )
    return items


def is_actionable_supplier_order(order: dict[str, Any]) -> bool:
    return str(order.get("status") or "") in {"published", "accepted", "exception_reported"}


def _supplier_order_queue_hint(status: str, requires_price: bool) -> str:
    if status == "published":
        return "请提交报价和交期" if requires_price else "请确认是否接单"
    if status == "accepted":
        return "可登记发货或上报异常"
    if status == "exception_reported":
        return "异常已上报，关注后续处理"
    return "待处理"


def _first_non_empty_str(source: Any, *keys: str) -> str | None:
    if not isinstance(source, Mapping):
        return None
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None
