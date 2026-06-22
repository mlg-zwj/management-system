"""供应商接单 payload 构造。"""

from __future__ import annotations

from datetime import datetime
from typing import Any


def supplier_order_accepted_order_payload(
    current_payload: Any,
    *,
    assignment: Any,
    reply: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    return {
        **_dict(current_payload),
        "acceptedSupplier": {
            "orderSupplierId": str(assignment.id),
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "deliveryDate": reply.get("deliveryDate"),
            "acceptedAt": now.isoformat(),
        },
        "backendReturn": {
            "type": "supplier_order_accepted",
            "status": "accepted",
            "message": "供应商已确认接单。",
            "orderSupplierId": str(assignment.id),
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "updatedAt": now.isoformat(),
        },
    }


def supplier_order_accepted_sibling_payload(
    current_payload: Any,
    *,
    reason: str,
    now: datetime,
) -> dict[str, Any]:
    return {
        **_dict(current_payload),
        "closedReason": reason,
        "closedAt": now.isoformat(),
    }


def supplier_order_accepted_callback_payload(
    *,
    order: Any,
    assignment: Any,
    reply: dict[str, Any],
    erp_order_id: int | None,
    dispatch_id: int | None,
    now: datetime,
) -> dict[str, Any]:
    return {
        "eventType": "supplier_order_accepted",
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "erpOrderId": erp_order_id,
        "dispatchId": dispatch_id,
        "erpDispatchId": dispatch_id,
        "purchaseOrderId": str(order.id),
        "orderSupplierId": str(assignment.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "reply": reply,
        "acceptedAt": now.isoformat(),
    }


def erp_order_id_from_order(order: Any) -> int | None:
    payload = _dict(getattr(order, "payload", None))
    for value in (
        payload.get("erpOrderId"),
        payload.get("purchaseOrderErpId"),
        getattr(order, "external_order_id", None),
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def dispatch_id_from_assignment(assignment: Any) -> int | None:
    payload = _dict(getattr(assignment, "payload", None))
    for value in (
        payload.get("dispatchId"),
        payload.get("erpDispatchId"),
        payload.get("orderSupplierId"),
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _int_or_none(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
