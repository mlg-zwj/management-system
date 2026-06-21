"""供应商发货通知 payload 的共享解析函数。"""

from __future__ import annotations

from typing import Any


def shipment_details(shipment_payload: dict[str, Any]) -> list[dict[str, Any]]:
    detail_list = shipment_payload.get("detailList")
    return (
        [item for item in detail_list if isinstance(item, dict)]
        if isinstance(detail_list, list)
        else []
    )


def shipment_quantity(details: list[dict[str, Any]]) -> float:
    return sum(float_or_zero(item.get("deliveryQty")) for item in details)


def order_no(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    return str(payload.get("orderNo") or purchase_order.get("orderNo") or "未返回单号")


def float_or_zero(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def delivery_no(payload: dict[str, Any]) -> str | None:
    delivery_no_value = payload.get("deliveryNo") or payload.get("delivery_no")
    if delivery_no_value not in (None, ""):
        return str(delivery_no_value)
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            nested_delivery_no = value.get("deliveryNo") or value.get("delivery_no")
            if nested_delivery_no not in (None, ""):
                return str(nested_delivery_no)
    return None


def delivery_id(payload: dict[str, Any]) -> Any:
    delivery_id_value = payload.get("deliveryId") or payload.get("delivery_id") or payload.get(
        "id"
    )
    if delivery_id_value not in (None, ""):
        return delivery_id_value
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            nested_delivery_id = (
                value.get("deliveryId") or value.get("delivery_id") or value.get("id")
            )
            if nested_delivery_id not in (None, ""):
                return nested_delivery_id
    return None
