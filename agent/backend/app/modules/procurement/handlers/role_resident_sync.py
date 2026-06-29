"""Role-resident session synchronization backed by ERP realtime data."""

from __future__ import annotations

from typing import Any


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
