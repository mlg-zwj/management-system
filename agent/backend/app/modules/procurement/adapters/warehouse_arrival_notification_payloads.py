"""仓库到货提醒通知 payload 和文案。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.app.modules.procurement.adapters.shipment_notification_utils import (
    delivery_id,
    delivery_no,
    float_or_zero,
    order_no,
    shipment_details,
    shipment_quantity,
)


def warehouse_arrival_notification(
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> dict[str, Any]:
    details = shipment_details(shipment_payload)
    delivery_no_value = delivery_no(erp_result)
    delivery_id_value = delivery_id(erp_result)
    purchase_order_no = order_no(assignment)
    supplier_name = str(assignment.get("supplierName") or "当前供应商")
    expected_arrival_time = shipment_payload.get("expectedArrivalTime")
    created_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{purchase_order_no}:{delivery_no_value or delivery_id_value or created_at}",
        "type": "supplier_shipment_arrival_pending",
        "orderSupplierId": assignment.get("id"),
        "purchaseOrderNo": purchase_order_no,
        "deliveryNo": delivery_no_value,
        "deliveryId": delivery_id_value,
        "supplierName": supplier_name,
        "detailCount": len(details),
        "quantity": shipment_quantity(details),
        "logisticsNo": shipment_payload.get("logisticsNo"),
        "expectedArrivalTime": expected_arrival_time,
        "receiveSiteName": shipment_payload.get("receiveSiteName"),
        "receiveSiteType": shipment_payload.get("receiveSiteType"),
        "receiverAddress": shipment_payload.get("receiverAddress"),
        "createdAt": created_at,
    }


def warehouse_arrival_message(notification: dict[str, Any]) -> str:
    order_no_value = notification.get("purchaseOrderNo") or "当前订单"
    delivery_no_value = notification.get("deliveryNo") or "ERP 发货单"
    supplier_name = notification.get("supplierName") or "供应商"
    detail_count = notification.get("detailCount") or 0
    quantity = float_or_zero(notification.get("quantity"))
    site = notification.get("receiveSiteName") or "未返回收货点"
    expected = notification.get("expectedArrivalTime")
    logistics_no = notification.get("logisticsNo")
    logistics_text = f"，物流/车牌 {logistics_no}" if logistics_no else ""
    expected_text = f"，预计到货 {expected}" if expected else ""
    return (
        f"到货提醒：{supplier_name} 已登记发货 {order_no_value}，发货单 {delivery_no_value}，"
        f"{detail_count} 条明细，数量 {quantity:g}，收货点 {site}"
        f"{logistics_text}{expected_text}。请确认到货并安排入库。"
    )
