"""采购员供应商发货通知 payload 和文案。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.app.modules.procurement.adapters.shipment_notification_utils import (
    delivery_id,
    delivery_no,
    float_or_zero,
    shipment_details,
    shipment_quantity,
)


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
    details = shipment_details(shipment_payload)
    delivery_no_value = delivery_no(erp_result)
    delivery_id_value = delivery_id(erp_result)
    event_at = datetime.now(timezone.utc).isoformat()
    notification_id = (
        f"{purchase_order_id}:{order_supplier_id}:shipment:"
        f"{delivery_no_value or delivery_id_value or event_at}"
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
        "deliveryNo": delivery_no_value,
        "deliveryId": delivery_id_value,
        "detailCount": len(details),
        "quantity": shipment_quantity(details),
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": shipment_payload.get("expectedArrivalTime"),
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def buyer_supplier_order_shipment_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    delivery_no_value = notification.get("deliveryNo") or "ERP 发货单"
    detail_count = notification.get("detailCount") or 0
    quantity = float_or_zero(notification.get("quantity"))
    logistics_no = notification.get("logisticsNo")
    expected = notification.get("expectedArrivalTime")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"发货提醒：{supplier_name} 已登记发货 {order_no}，发货单 {delivery_no_value}，"
        f"{detail_count} 条明细，数量 {quantity:g}{logistics_text}{expected_text}。"
        "请持续关注到货和剩余交付进度。"
    )
