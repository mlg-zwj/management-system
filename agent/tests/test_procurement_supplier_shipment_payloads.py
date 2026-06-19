from __future__ import annotations

from datetime import datetime, timezone

from backend.app.modules.procurement.adapters.supplier_shipment_payloads import (
    supplier_assignment_shipment_payload,
    supplier_order_shipment_payload,
    supplier_shipment_record_payload,
)


def test_supplier_shipment_record_payload_adds_recorded_at() -> None:
    now = datetime(2026, 6, 19, 12, 0, tzinfo=timezone.utc)

    payload = supplier_shipment_record_payload(
        {"deliveryNo": "DN-001"},
        now=now,
    )

    assert payload == {"deliveryNo": "DN-001", "recordedAt": now.isoformat()}


def test_supplier_assignment_shipment_payload_prepends_and_limits_rows() -> None:
    payload = supplier_assignment_shipment_payload(
        {"shipments": [{"deliveryNo": f"DN-{index}"} for index in range(60)]},
        shipment={"deliveryNo": "DN-new"},
    )

    assert payload["lastShipment"] == {"deliveryNo": "DN-new"}
    assert payload["shipments"][0] == {"deliveryNo": "DN-new"}
    assert len(payload["shipments"]) == 50


def test_supplier_order_shipment_payload_sets_backend_return() -> None:
    now = datetime(2026, 6, 19, 12, 0, tzinfo=timezone.utc)

    payload = supplier_order_shipment_payload(
        {"erpOrderId": 8801, "shipments": [{"deliveryNo": "DN-old"}]},
        shipment={"deliveryNo": "DN-new"},
        now=now,
    )

    assert payload["erpOrderId"] == 8801
    assert payload["shipments"][0] == {"deliveryNo": "DN-new"}
    assert payload["lastShipment"] == {"deliveryNo": "DN-new"}
    assert payload["backendReturn"] == {
        "type": "supplier_delivery_created",
        "status": "shipping",
        "message": "供应商已登记发货，等待仓库到货确认。",
        "updatedAt": now.isoformat(),
    }
