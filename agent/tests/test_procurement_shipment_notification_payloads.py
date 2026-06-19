from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_shipment_notification_payloads import (
    buyer_supplier_order_shipment_message,
    buyer_supplier_order_shipment_notification,
)
from backend.app.modules.procurement.adapters.supplier_shipment_notification_payloads import (
    supplier_shipment_message,
)
from backend.app.modules.procurement.adapters.warehouse_arrival_notification_payloads import (
    warehouse_arrival_message,
    warehouse_arrival_notification,
)


def _assignment() -> dict:
    return {
        "id": "assignment-1",
        "purchaseOrderId": "order-1",
        "supplierCode": "S-001",
        "supplierName": "供应商A",
        "status": "shipment_recorded",
        "payload": {"orderNo": "PO-001", "requestNo": "REQ-001"},
        "order": {
            "id": "order-1",
            "buyerUserId": "buyer-1",
            "orderNo": "PO-from-order",
            "requestNo": "REQ-from-order",
            "payload": {"orderNo": "PO-from-payload", "requestNo": "REQ-from-payload"},
        },
    }


def _shipment_payload() -> dict:
    return {
        "detailList": [
            {"purchaseOrderDetailId": 11, "deliveryQty": "2.5"},
            {"purchaseOrderDetailId": 12, "deliveryQty": 3},
            "bad-row",
        ],
        "logisticsNo": "粤B12345",
        "expectedArrivalTime": "2026-06-20 10:30:00",
        "receiveSiteName": "一号仓",
        "receiveSiteType": "factory",
        "receiverAddress": "青岛仓",
    }


def test_buyer_shipment_notification_uses_shared_delivery_summary() -> None:
    notification = buyer_supplier_order_shipment_notification(
        _assignment(),
        _shipment_payload(),
        {"data": {"deliveryNo": "DN-001", "deliveryId": 9901}},
    )

    assert notification is not None
    assert notification["id"] == "order-1:assignment-1:shipment:DN-001"
    assert notification["orderNo"] == "PO-001"
    assert notification["deliveryNo"] == "DN-001"
    assert notification["deliveryId"] == 9901
    assert notification["detailCount"] == 2
    assert notification["quantity"] == 5.5
    message = buyer_supplier_order_shipment_message(notification)
    assert "发货提醒：供应商A 已登记发货 PO-001" in message
    assert "数量 5.5" in message
    assert "预计到货 2026-06-20 10:30:00" in message


def test_supplier_and_warehouse_shipment_messages_share_delivery_fields() -> None:
    assignment = _assignment()
    shipment_payload = _shipment_payload()
    erp_result = {"deliveryNo": "DN-001"}

    supplier_message = supplier_shipment_message(assignment, shipment_payload, erp_result)
    warehouse_notification = warehouse_arrival_notification(
        assignment,
        shipment_payload,
        erp_result,
    )
    warehouse_message = warehouse_arrival_message(warehouse_notification)

    assert supplier_message == "已登记发货：PO-001，DN-001，2 条明细，数量 5.5。等待仓库到货确认。"
    assert warehouse_notification["purchaseOrderNo"] == "PO-001"
    assert warehouse_notification["deliveryNo"] == "DN-001"
    assert warehouse_notification["detailCount"] == 2
    assert warehouse_notification["quantity"] == 5.5
    assert "到货提醒：供应商A 已登记发货 PO-001" in warehouse_message
    assert "收货点 一号仓" in warehouse_message
