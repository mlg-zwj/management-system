"""采购订单 ORM 行到前端/API payload 的适配。"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.app.db.models import (
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)


def supplier_payload(row: ProcurementSupplier) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "externalSupplierId": row.external_supplier_id,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "category": row.category,
        "region": row.region,
        "contactName": row.contact_name,
        "contactPhone": row.contact_phone,
        "supplierRank": row.supplier_rank,
        "paymentTerms": row.payment_terms,
        "authUserId": str(row.auth_user_id) if row.auth_user_id else None,
        "isActive": row.is_active,
        "status": row.status,
        "remark": row.remark,
        "metadata": row.metadata_,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "updatedAt": row.updated_at.isoformat() if row.updated_at else None,
    }


def purchase_order_payload(row: ProcurementPurchaseOrder | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "id": str(row.id),
        "sourceSessionId": str(row.source_session_id) if row.source_session_id else None,
        "buyerUserId": str(row.buyer_user_id),
        "requestKey": row.request_key,
        "externalOrderId": row.external_order_id,
        "orderNo": row.order_no,
        "requestNo": row.request_no,
        "orderType": row.order_type,
        "priceStatus": row.price_status,
        "businessStage": row.business_stage,
        "status": row.status,
        "sourceFileId": row.source_file_id,
        "sourceFilename": row.source_filename,
        "payload": json_object_payload(row.payload),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "quoteExpiresAt": row.quote_expires_at.isoformat() if row.quote_expires_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def order_supplier_payload(
    row: ProcurementOrderSupplier,
    order: ProcurementPurchaseOrder | None,
) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "purchaseOrderId": str(row.purchase_order_id),
        "supplierId": str(row.supplier_id),
        "supplierAuthUserId": str(row.supplier_auth_user_id)
        if row.supplier_auth_user_id
        else None,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "priorityIndex": row.priority_index,
        "status": row.status,
        "payload": json_object_payload(row.payload),
        "reply": json_object_payload(row.reply) if row.reply is not None else None,
        "order": purchase_order_payload(order),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "deadlineAt": row.deadline_at.isoformat() if row.deadline_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "repliedAt": row.replied_at.isoformat() if row.replied_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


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


def erp_order_snapshot_request(order_payload: dict[str, Any]) -> dict[str, Any] | None:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
    filters: dict[str, Any] = {}
    order_no = _str_or_none(
        order_payload.get("orderNo")
        or payload.get("orderNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("orderNo")
        or erp_payload.get("externalOrderNo")
    )
    if order_no:
        filters["orderNo"] = order_no
    else:
        external_order_id = _int_or_none(
            erp_payload.get("orderId")
            or erp_payload.get("id")
            or order_payload.get("externalOrderId")
            or payload.get("externalOrderId")
        )
        if external_order_id is not None:
            filters["orderId"] = external_order_id
        else:
            request_no = _str_or_none(
                order_payload.get("requestNo")
                or payload.get("requestNo")
                or erp_payload.get("requestNo")
            )
            if request_no:
                filters["keyword"] = request_no
    if not filters:
        return None
    display = filters.get("orderNo") or filters.get("orderId") or filters.get("keyword")
    return {
        "intent": "order_detail",
        "scope": "current_user",
        "question": f"同步采购订单真实发货和入库进度：{display}",
        "filters": filters,
        "pageNum": 1,
        "pageSize": 1,
        "readOnly": True,
    }


def first_erp_order(response: dict[str, Any]) -> dict[str, Any] | None:
    sources = [response, _dict(response.get("data"))]
    for source in sources:
        direct = _dict(source.get("order") or source.get("purchaseOrder"))
        if direct:
            return direct
        orders = _list_dicts(source.get("orders") or source.get("rows") or source.get("items"))
        if orders:
            return orders[0]
    return None


def merge_erp_purchase_order_snapshot(
    order_payload: dict[str, Any],
    erp_order: dict[str, Any],
) -> None:
    payload = _dict(order_payload.get("payload"))
    existing_erp_payload = _dict(payload.get("erpPayload"))
    snapshot = dict(erp_order)
    payload["erpPayload"] = {
        **existing_erp_payload,
        **snapshot,
        "progressSnapshot": snapshot,
    }
    payload["erpProgress"] = snapshot
    order_payload["payload"] = payload
    order_payload["erpProgress"] = snapshot


def supplier_partner_ids_from_order_payload(order_payload: dict[str, Any]) -> list[int]:
    ids: list[int] = []
    assignments = _list_dicts(order_payload.get("assignments"))
    preferred_statuses = {
        "accepted",
        "published",
        "exception_reported",
        "delivery_created",
        "shipping",
        "delivering",
    }
    preferred_assignments = [
        assignment
        for assignment in assignments
        if (_str_or_none(assignment.get("status")) or "").strip().lower() in preferred_statuses
    ]
    for assignment in preferred_assignments or assignments:
        payload = _dict(assignment.get("payload"))
        supplier = _dict(payload.get("supplier"))
        candidates = [
            assignment.get("partnerId"),
            assignment.get("externalSupplierId"),
            payload.get("partnerId"),
            payload.get("externalSupplierId"),
            payload.get("supplierId"),
            supplier.get("partnerId"),
            supplier.get("externalSupplierId"),
            supplier.get("supplierId"),
        ]
        supplier_code = _str_or_none(assignment.get("supplierCode") or payload.get("supplierCode"))
        if supplier_code and supplier_code.upper().startswith("ERP-"):
            candidates.append(supplier_code[4:])
        for value in candidates:
            partner_id = _int_or_none(value)
            if partner_id is not None and partner_id not in ids:
                ids.append(partner_id)
    return ids


def delivery_metric_material_key(row: dict[str, Any]) -> str | None:
    material_no = _str_or_none(
        row.get("materialNo")
        or row.get("material_no")
        or row.get("partNo")
        or row.get("part_no")
        or row.get("specification")
    )
    if not material_no:
        return None
    mold_no = _str_or_none(row.get("moldNo") or row.get("mold_no")) or ""
    return f"{material_no.strip()}|{mold_no.strip()}".lower()


def erp_page_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _list_dicts(payload.get("rows") or payload.get("items"))
    data = _dict(payload.get("data"))
    if not rows:
        rows = _list_dicts(data.get("rows") or data.get("items"))
    return rows


def first_erp_data_object(payload: dict[str, Any]) -> dict[str, Any]:
    data = _dict(payload.get("data"))
    return data or _dict(payload.get("delivery")) or payload


def merge_delivery_metrics_into_details(
    details: list[dict[str, Any]],
    *,
    delivered_by_key: dict[str, float],
    arrived_by_key: dict[str, float],
    inbound_by_key: dict[str, float],
) -> list[dict[str, Any]]:
    merged_details: list[dict[str, Any]] = []
    for detail in details:
        key = delivery_metric_material_key(detail)
        if key and key in delivered_by_key:
            delivered_quantity = delivered_by_key.get(key, 0.0)
            arrived_quantity = arrived_by_key.get(key, 0.0)
            received_quantity = inbound_by_key.get(key, 0.0)
            total_quantity = _float_or_none(
                detail.get("quantity")
                or detail.get("qty")
                or detail.get("totalQuantity")
                or detail.get("total_quantity")
                or detail.get("orderQuantity")
                or detail.get("order_quantity")
            )
            delivery_status = "delivered"
            delivery_status_label = "已发货，待到货"
            if total_quantity is not None and delivered_quantity < total_quantity:
                delivery_status = "partial_delivery"
                delivery_status_label = (
                    f"部分发货 {delivered_quantity:g}/{total_quantity:g}，待到货"
                )
            merged_details.append(
                {
                    **detail,
                    "supplierDeliveryQuantity": delivered_quantity,
                    "supplierDeliveredQuantity": delivered_quantity,
                    "deliveryQuantity": delivered_quantity,
                    "deliveryQty": delivered_quantity,
                    "deliveryStatus": delivery_status,
                    "deliveryStatusLabel": delivery_status_label,
                    "shipmentStatus": delivery_status,
                    "shipmentStatusLabel": delivery_status_label,
                    "arrivalConfirmedQuantity": arrived_quantity,
                    "receivedQuantity": received_quantity,
                }
            )
        else:
            merged_details.append(detail)
    return merged_details


def json_object_payload(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return value if isinstance(value, dict) else {}


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _str_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
