"""采购订单 ERP 快照和到货指标 payload。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.order_payload_utils import (
    _dict,
    _float_or_none,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.split_group_categories import (
    split_groups_from_payload,
)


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
    details = _list_dicts(payload.get("details")) or _list_dicts(snapshot.get("details"))
    split_groups = split_groups_from_payload(snapshot, fallback_details=details) or split_groups_from_payload(
        payload,
        fallback_details=details,
    )
    if split_groups:
        snapshot["splitGroups"] = split_groups
        payload["splitGroups"] = split_groups
    payload["erpPayload"] = {
        **existing_erp_payload,
        **snapshot,
        "progressSnapshot": snapshot,
    }
    payload["erpProgress"] = snapshot
    payload["erpEvidence"] = "purchase_order"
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
