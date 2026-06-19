"""采购、供应商旧队列到角色待办的兼容 adapter。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from backend.app.platform.tasks.role_queue import RoleQueueTaskItem

FindRoleResidentSession = Callable[[str], Awaitable[Any | None]]
ListPurchaseOrders = Callable[[], Awaitable[list[dict[str, Any]]]]
ListSupplierOrders = Callable[[], Awaitable[list[dict[str, Any]]]]

PROCUREMENT_TASK_KIND_ALIASES = {
    "procurement_intake": "buyer_procurement_task",
    "supplier_order_response": "supplier_order",
}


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
                items.append(
                    RoleQueueTaskItem(
                        id=_first_non_empty_str(task, "id"),
                        kind="buyer_procurement_task",
                        title=f"待拆单：{title}",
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


def procurement_role_queue_kind_aliases() -> Mapping[str, str]:
    return PROCUREMENT_TASK_KIND_ALIASES


def procurement_role_queue_role_keys(role_key: str) -> tuple[str, ...]:
    normalized = role_key.strip().lower()
    if normalized == "purchase_manager":
        return ("purchase_manager", "purchase_user")
    if normalized:
        return (normalized,)
    return ()


def buyer_quote_notifications_from_order(order: dict[str, Any]) -> list[dict[str, Any]]:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    business_stage = order.get("businessStage") or payload.get("businessStage")
    if business_stage != "quote":
        return []
    quote_results = payload.get("quoteResults")
    if not isinstance(quote_results, list):
        return []
    assignments = order.get("assignments")
    assignment_items = assignments if isinstance(assignments, list) else []
    assignments_by_id = {
        str(item.get("id")): item
        for item in assignment_items
        if isinstance(item, dict) and item.get("id")
    }
    details = payload.get("details")
    candidate_suppliers = payload.get("candidateSuppliers")
    notifications = []
    for quote in quote_results:
        if not isinstance(quote, dict):
            continue
        order_supplier_id = str(quote.get("orderSupplierId") or "")
        if not order_supplier_id:
            continue
        assignment = assignments_by_id.get(order_supplier_id) or {}
        supplier_name = (
            quote.get("supplierName")
            or assignment.get("supplierName")
            or quote.get("supplierCode")
            or "供应商"
        )
        quoted_at = quote.get("quotedAt") or assignment.get("repliedAt")
        notifications.append(
            {
                "id": f"{order.get('id')}:{order_supplier_id}",
                "purchaseOrderId": order.get("id"),
                "orderSupplierId": order_supplier_id,
                "orderNo": payload.get("orderNo") or order.get("orderNo"),
                "requestNo": payload.get("requestNo") or order.get("requestNo"),
                "status": order.get("status"),
                "supplierCode": quote.get("supplierCode") or assignment.get("supplierCode"),
                "supplierName": supplier_name,
                "detailCount": len(details) if isinstance(details, list) else 0,
                "supplierCount": len(candidate_suppliers)
                if isinstance(candidate_suppliers, list)
                else len(assignments) if isinstance(assignments, list) else 0,
                "quoteCount": len([item for item in quote_results if isinstance(item, dict)]),
                "quotedAt": quoted_at,
                "quoteExpiresAt": order.get("quoteExpiresAt") or payload.get("quoteExpiresAt"),
                "quoteResult": quote,
                "order": order,
            }
        )
    return notifications


def is_actionable_buyer_quote_notification(notification: dict[str, Any]) -> bool:
    return str(notification.get("status") or "") in {
        "quote_collecting",
        "awaiting_backend_order",
        "quote_expired",
    }


def is_actionable_supplier_order(order: dict[str, Any]) -> bool:
    return str(order.get("status") or "") in {"published", "accepted", "exception_reported"}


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
    if task.get("status") != "pending_split":
        return False
    return bool(
        _first_non_empty_str(
            task,
            "requestNo",
            "orderNo",
            "externalRequestId",
            "externalOrderId",
            "requestKey",
        )
    )


def _supplier_order_queue_hint(status: str, requires_price: bool) -> str:
    if status == "published":
        return "请提交报价和交期" if requires_price else "请确认是否接单"
    if status == "accepted":
        return "可登记发货或上报异常"
    if status == "exception_reported":
        return "异常已上报，关注后续处理"
    return "待处理"
