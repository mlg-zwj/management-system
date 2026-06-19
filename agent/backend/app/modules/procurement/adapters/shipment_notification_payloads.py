"""供应商发货后采购、供应商、仓库通知 payload 和文案。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def buyer_supplier_order_shipment_notification(
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any] | None:
    purchase_order = order.get("order") if isinstance(order.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    purchase_order_id = purchase_order.get("id") or order.get("purchaseOrderId")
    order_supplier_id = order.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    details = _shipment_details(shipment_payload)
    delivery_no = _delivery_no(erp_result)
    delivery_id = _delivery_id(erp_result)
    event_at = datetime.now(timezone.utc).isoformat()
    notification_id = (
        f"{purchase_order_id}:{order_supplier_id}:shipment:"
        f"{delivery_no or delivery_id or event_at}"
    )
    return {
        "id": notification_id,
        "kind": "shipment",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": order.get("status"),
        "supplierCode": order.get("supplierCode"),
        "supplierName": order.get("supplierName") or "供应商",
        "deliveryNo": delivery_no,
        "deliveryId": delivery_id,
        "detailCount": len(details),
        "quantity": _shipment_quantity(details),
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": shipment_payload.get("expectedArrivalTime"),
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def buyer_supplier_order_shipment_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    delivery_no = notification.get("deliveryNo") or "ERP 发货单"
    detail_count = notification.get("detailCount") or 0
    quantity = _float_or_zero(notification.get("quantity"))
    logistics_no = notification.get("logisticsNo")
    expected = notification.get("expectedArrivalTime")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"发货提醒：{supplier_name} 已登记发货 {order_no}，发货单 {delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}{logistics_text}{expected_text}。"
        "请持续关注到货和剩余交付进度。"
    )


def supplier_shipment_message(
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> str:
    details = _shipment_details(shipment_payload)
    delivery_no = _delivery_no(erp_result) or "ERP 发货单"
    return (
        f"已登记发货：{_order_no(assignment)}，{delivery_no}，"
        f"{len(details)} 条明细，数量 {_shipment_quantity(details):g}。等待仓库到货确认。"
    )


def warehouse_arrival_notification(
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any]:
    details = _shipment_details(shipment_payload)
    delivery_no = _delivery_no(erp_result)
    delivery_id = _delivery_id(erp_result)
    order_no = _order_no(assignment)
    supplier_name = str(assignment.get("supplierName") or "当前供应商")
    expected_arrival_time = shipment_payload.get("expectedArrivalTime")
    created_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{order_no}:{delivery_no or delivery_id or created_at}",
        "type": "supplier_shipment_arrival_pending",
        "orderSupplierId": assignment.get("id"),
        "purchaseOrderNo": order_no,
        "deliveryNo": delivery_no,
        "deliveryId": delivery_id,
        "supplierName": supplier_name,
        "detailCount": len(details),
        "quantity": _shipment_quantity(details),
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": expected_arrival_time,
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "receiveSiteType": shipment_payload.get("receiveSiteType"),
        "receiverAddress": shipment_payload.get("receiverAddress"),
        "createdAt": created_at,
    }


def warehouse_arrival_message(notification: dict[str, Any]) -> str:
    order_no = notification.get("purchaseOrderNo") or "当前订单"
    delivery_no = notification.get("deliveryNo") or "ERP 发货单"
    supplier_name = notification.get("supplierName") or "供应商"
    detail_count = notification.get("detailCount") or 0
    quantity = _float_or_zero(notification.get("quantity"))
    site = notification.get("receiveSiteName") or "未返回收货点"
    expected = notification.get("expectedArrivalTime")
    logistics_no = notification.get("logisticsNo")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"到货提醒：{supplier_name} 已登记发货 {order_no}，发货单 {delivery_no}，"
        f"{detail_count} 条明细，数量 {quantity:g}，收货点 {site}"
        f"{logistics_text}{expected_text}。请确认到货并安排入库。"
    )


def _shipment_details(shipment_payload: dict[str, Any]) -> list[dict[str, Any]]:
    detail_list = shipment_payload.get("detailList")
    return (
        [item for item in detail_list if isinstance(item, dict)]
        if isinstance(detail_list, list)
        else []
    )


def _shipment_quantity(details: list[dict[str, Any]]) -> float:
    return sum(_float_or_zero(item.get("deliveryQty")) for item in details)


def _order_no(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    return str(payload.get("orderNo") or purchase_order.get("orderNo") or "未返回单号")


def _float_or_zero(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _delivery_no(payload: dict[str, Any]) -> str | None:
    delivery_no = payload.get("deliveryNo") or payload.get("delivery_no")
    if delivery_no not in (None, ""):
        return str(delivery_no)
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            nested_delivery_no = value.get("deliveryNo") or value.get("delivery_no")
            if nested_delivery_no not in (None, ""):
                return str(nested_delivery_no)
    return None


def _delivery_id(payload: dict[str, Any]) -> Any:
    delivery_id = payload.get("deliveryId") or payload.get("delivery_id") or payload.get("id")
    if delivery_id not in (None, ""):
        return delivery_id
    for key in ("delivery", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            nested_delivery_id = (
                value.get("deliveryId") or value.get("delivery_id") or value.get("id")
            )
            if nested_delivery_id not in (None, ""):
                return nested_delivery_id
    return None
