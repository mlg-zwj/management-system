"""采购相关角色常驻会话的兼容快照同步。"""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters import buyer_execution_visibility
from backend.app.modules.procurement.adapters.buyer_quote_notifications import (
    buyer_quote_notifications_from_order,
    is_actionable_buyer_quote_notification,
)

PURCHASE_MANAGER_EXECUTION_STATE_KEYS = buyer_execution_visibility.BUYER_EXECUTION_STATE_KEYS


async def sync_purchase_manager_execution_state(
    *,
    session_state: Any,
    snapshot: Any,
) -> Any:
    buyer_snapshot = await session_state.find_role_resident_session("purchase_user")
    if buyer_snapshot is None:
        return snapshot

    source_state = dict(buyer_snapshot.state)
    target_state = dict(snapshot.state)
    patch: dict[str, Any] = {}
    for key in PURCHASE_MANAGER_EXECUTION_STATE_KEYS:
        if key not in source_state and key not in target_state:
            continue
        source_value = source_state.get(key, [])
        if target_state.get(key) != source_value:
            patch[key] = source_value

    if not patch:
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


async def sync_supplier_resident_orders(
    *,
    session_state: Any,
    snapshot: Any,
    supplier_orders: list[dict[str, Any]],
    erp_user: Any | None,
) -> Any:
    state = dict(snapshot.state)
    current_orders = [
        item
        for item in state.get("supplier_orders", [])
        if isinstance(item, dict) and item.get("id")
    ]
    merged_by_id = {str(item.get("id")): item for item in current_orders}
    new_orders = []
    for order in supplier_orders:
        order_id = str(order.get("id") or "")
        if not order_id:
            continue
        if order_id not in merged_by_id:
            new_orders.append(order)
        merged_by_id[order_id] = order

    ordered_ids = [str(item.get("id")) for item in supplier_orders if item.get("id")]
    next_orders = [merged_by_id[item_id] for item_id in ordered_ids if item_id in merged_by_id]

    active_order_ids = {str(item.get("id")) for item in supplier_orders if item.get("id")}
    messages = [
        item
        for item in state.get("messages", [])
        if isinstance(item, dict)
        and (
            not item.get("supplierOrderId")
            or str(item.get("supplierOrderId")) in active_order_ids
        )
    ]
    existing_message_order_ids = {
        str(item.get("supplierOrderId"))
        for item in messages
        if item.get("supplierOrderId")
    }
    for order in reversed(new_orders):
        order_id = str(order.get("id") or "")
        if not order_id or order_id in existing_message_order_ids:
            continue
        messages.append(
            {
                "role": "assistant",
                "content": supplier_resident_order_message(order),
                "supplierOrderId": order_id,
            }
        )

    patch: dict[str, Any] = {
        "supplier_orders": next_orders[:50],
        "messages": messages[-80:],
    }
    if next_orders:
        patch["status"] = "supplier_resident_active"
    elif state.get("status") == "supplier_resident_active":
        patch["status"] = "supplier_resident_idle"
    if erp_user is not None and erp_user.partner_id_int is not None:
        patch["erpPartnerId"] = erp_user.partner_id_int
        patch["erpPartnerName"] = erp_user.partner_name

    if all(state.get(key) == value for key, value in patch.items()):
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


async def sync_buyer_resident_quotes(
    *,
    session_state: Any,
    snapshot: Any,
    purchase_orders: list[dict[str, Any]],
    buyer_user_id: str,
    include_all: bool,
    settings: Settings | None = None,
) -> Any:
    state = dict(snapshot.state)
    terminal_nos, terminal_ids = await buyer_execution_visibility.terminal_purchase_request_identities(
        state=state,
        purchase_orders=purchase_orders,
        settings=settings or get_settings(),
    )
    state = buyer_execution_visibility.without_terminal_purchase_requests(state, terminal_nos, terminal_ids)
    purchase_orders = [
        order
        for order in purchase_orders
        if not buyer_execution_visibility.matches_terminal_purchase_request(order, terminal_nos, terminal_ids)
    ]
    current_notifications = [
        item
        for item in state.get("buyer_quote_notifications", [])
        if isinstance(item, dict) and item.get("id")
        and not buyer_execution_visibility.matches_terminal_purchase_request(item, terminal_nos, terminal_ids)
    ]
    current_ids = {str(item.get("id")) for item in current_notifications}
    merged_by_id: dict[str, dict[str, Any]] = {}
    new_notifications: list[dict[str, Any]] = []

    for order in purchase_orders:
        if not include_all and str(order.get("buyerUserId") or "") != buyer_user_id:
            continue
        for notification in buyer_quote_notifications_from_order(order):
            if not is_actionable_buyer_quote_notification(notification):
                continue
            notification_id = str(notification.get("id") or "")
            if not notification_id:
                continue
            if notification_id not in current_ids:
                new_notifications.append(notification)
            merged_by_id[notification_id] = notification

    ordered_ids = [
        str(item.get("id"))
        for item in sorted(
            merged_by_id.values(),
            key=lambda item: str(item.get("quotedAt") or item.get("createdAt") or ""),
            reverse=True,
        )
        if item.get("id")
    ]
    next_notifications = [
        merged_by_id[item_id] for item_id in ordered_ids if item_id in merged_by_id
    ]

    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    existing_message_quote_ids = {
        str(item.get("buyerQuoteNotificationId"))
        for item in messages
        if item.get("buyerQuoteNotificationId")
    }
    for notification in reversed(new_notifications):
        notification_id = str(notification.get("id") or "")
        if not notification_id or notification_id in existing_message_quote_ids:
            continue
        messages.append(
            {
                "role": "assistant",
                "content": buyer_quote_notification_message(notification),
                "buyerQuoteNotificationId": notification_id,
            }
        )

    patch: dict[str, Any] = {
        "buyer_quote_notifications": next_notifications[:80],
        "messages": messages[-100:],
    }
    for key in ("buyer_procurement_tasks", "buyer_procurement_task_history"):
        if state.get(key) != snapshot.state.get(key):
            patch[key] = state.get(key, [])
    if next_notifications:
        patch["status"] = "buyer_resident_active"
    if all(snapshot.state.get(key) == value for key, value in patch.items()):
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


def buyer_quote_notification_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    detail_count = notification.get("detailCount") or 0
    quoted_at = notification.get("quotedAt") or "未返回时间"
    return f"{supplier_name} 已提交报价：{order_no}，共 {detail_count} 条明细，提交时间 {quoted_at}。"


def supplier_resident_order_message(order_assignment: dict[str, Any]) -> str:
    payload = order_assignment.get("payload")
    payload = payload if isinstance(payload, dict) else {}
    order = order_assignment.get("order")
    order = order if isinstance(order, dict) else {}
    order_no = _first_str(payload, "orderNo") or _first_str(order, "orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    if payload.get("requiresPrice") is False:
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )


def _first_str(source: Any, key: str) -> str | None:
    if not isinstance(source, dict):
        return None
    value = source.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None
