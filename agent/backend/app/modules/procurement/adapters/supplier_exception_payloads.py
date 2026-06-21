"""供应商异常 payload 和 ERP 回调 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import (
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters.order_payload_utils import (
    _first_present,
    _str_or_none,
    json_object_payload,
)


def order_exception_payload(row: ProcurementOrderException) -> dict[str, Any]:
    payload = json_object_payload(row.payload)
    flat_fields = supplier_exception_flat_fields(payload)
    return {
        "id": str(row.id),
        "orderSupplierId": str(row.order_supplier_id),
        "supplierAuthUserId": str(row.supplier_auth_user_id)
        if row.supplier_auth_user_id
        else None,
        "exceptionType": row.exception_type,
        "partName": row.part_name,
        "reason": row.reason,
        "requestedDeliveryDate": row.requested_delivery_date,
        "extraDays": row.extra_days,
        **flat_fields,
        "status": row.status,
        "payload": payload,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def supplier_exception_payload(
    payload: dict[str, Any],
    *,
    assignment: ProcurementOrderSupplier | None = None,
    order: ProcurementPurchaseOrder | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    source = json_object_payload(payload)
    occurred_at = _str_or_none(
        _first_present(source, "occurredAt", "occurred_at", "reportedAt", "reported_at")
    ) or (now.isoformat() if now is not None else None)
    exception_type = (
        _str_or_none(_first_present(source, "exceptionType", "exception_type", "type")) or "delay"
    )
    reason = (
        _str_or_none(_first_present(source, "reason", "remark", "description", "message"))
        or exception_type
    )
    part_name = _str_or_none(
        _first_present(
            source,
            "partName",
            "part_name",
            "affectedMaterial",
            "affected_material",
            "materialName",
            "material_name",
            "partNo",
            "part_no",
        )
    )
    requested_delivery_date = _str_or_none(
        _first_present(
            source,
            "requestedDeliveryDate",
            "requested_delivery_date",
            "deliveryDate",
            "delivery_date",
            "expectedDeliveryDate",
            "expected_delivery_date",
        )
    )
    affected_material = _str_or_none(
        _first_present(
            source,
            "affectedMaterial",
            "affected_material",
            "materialName",
            "material_name",
            "partName",
            "part_name",
        )
    )
    supplier_name = _str_or_none(_first_present(source, "supplierName", "supplier_name")) or (
        assignment.supplier_name if assignment is not None else None
    )
    order_no = _str_or_none(
        _first_present(
            source,
            "orderNo",
            "order_no",
            "purchaseOrderNo",
            "purchase_order_no",
            "relatedDocNo",
            "related_doc_no",
        )
    ) or (order.order_no if order is not None else None)
    normalized = {
        **source,
        "exceptionType": exception_type,
        "partName": part_name,
        "reason": reason,
        "requestedDeliveryDate": requested_delivery_date,
        "extraDays": _str_or_none(_first_present(source, "extraDays", "extra_days")),
        "severity": _str_or_none(
            _first_present(source, "severity", "level", "riskLevel", "risk_level")
        ),
        "level": _str_or_none(
            _first_present(source, "level", "severity", "riskLevel", "risk_level")
        ),
        "affectedMaterial": affected_material,
        "affectedMaterialNo": _str_or_none(
            _first_present(
                source,
                "affectedMaterialNo",
                "affected_material_no",
                "materialNo",
                "material_no",
            )
        ),
        "affectedQty": _first_present(source, "affectedQty", "affected_qty", "quantity", "qty"),
        "unit": _str_or_none(_first_present(source, "unit", "uom")),
        "orderNo": order_no,
        "requestKey": (
            order.request_key if order is not None else _str_or_none(source.get("requestKey"))
        ),
        "requestNo": _str_or_none(_first_present(source, "requestNo", "request_no"))
        or (order.request_no if order is not None else None),
        "supplierCode": _str_or_none(_first_present(source, "supplierCode", "supplier_code"))
        or (assignment.supplier_code if assignment is not None else None),
        "supplierName": supplier_name,
        "deliveryDate": _str_or_none(_first_present(source, "deliveryDate", "delivery_date"))
        or requested_delivery_date,
        "occurredAt": occurred_at,
        "expectedRecoveryAt": _str_or_none(
            _first_present(source, "expectedRecoveryAt", "expected_recovery_at")
        ),
        "remark": _str_or_none(_first_present(source, "remark", "description", "message")),
    }
    if "type" not in normalized:
        normalized["type"] = exception_type
    return {key: value for key, value in normalized.items() if value not in (None, "")}


def supplier_exception_callback_payload(
    *,
    event_type: str,
    assignment: ProcurementOrderSupplier,
    order: ProcurementPurchaseOrder,
    exception: ProcurementOrderException,
    exception_payload: dict[str, Any],
    occurred_at: str,
) -> dict[str, Any]:
    flat_fields = supplier_exception_flat_fields(exception_payload)
    exception_object = {
        **exception_payload,
        "id": str(exception.id),
        "exceptionId": str(exception.id),
        "createdAt": occurred_at,
    }
    return {
        "eventType": event_type,
        "orderSupplierId": str(assignment.id),
        "purchaseOrderId": str(order.id),
        "externalOrderId": order.external_order_id,
        "requestKey": order.request_key,
        "requestNo": order.request_no,
        "orderNo": order.order_no,
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        **flat_fields,
        "exception": exception_object,
        "createdAt": occurred_at,
    }


def supplier_exception_flat_fields(payload: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "exceptionId",
        "exceptionType",
        "type",
        "partName",
        "reason",
        "requestedDeliveryDate",
        "extraDays",
        "severity",
        "level",
        "affectedMaterial",
        "affectedMaterialNo",
        "affectedQty",
        "unit",
        "orderNo",
        "requestKey",
        "requestNo",
        "supplierCode",
        "supplierName",
        "deliveryDate",
        "occurredAt",
        "expectedRecoveryAt",
        "remark",
    )
    return {key: payload.get(key) for key in keys if payload.get(key) not in (None, "")}
