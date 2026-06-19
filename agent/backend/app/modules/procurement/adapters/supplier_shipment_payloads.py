"""供应商发货 payload 构造。"""

from __future__ import annotations

from datetime import datetime
from typing import Any


def supplier_shipment_record_payload(
    shipment: dict[str, Any],
    *,
    now: datetime,
) -> dict[str, Any]:
    return {**shipment, "recordedAt": now.isoformat()}


def supplier_assignment_shipment_payload(
    current_payload: Any,
    *,
    shipment: dict[str, Any],
) -> dict[str, Any]:
    payload = _dict(current_payload)
    shipments = _list_dicts(payload.get("shipments"))
    shipments.insert(0, shipment)
    return {
        **payload,
        "shipments": shipments[:50],
        "lastShipment": shipment,
    }


def supplier_order_shipment_payload(
    current_payload: Any,
    *,
    shipment: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    payload = _dict(current_payload)
    shipments = _list_dicts(payload.get("shipments"))
    shipments.insert(0, shipment)
    return {
        **payload,
        "shipments": shipments[:80],
        "lastShipment": shipment,
        "backendReturn": {
            "type": "supplier_delivery_created",
            "status": "shipping",
            "message": "供应商已登记发货，等待仓库到货确认。",
            "updatedAt": now.isoformat(),
        },
    }


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
