"""采购员 route action 后的订单投影 payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _positive_int,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_route_supplier_refs import (
    _supplier_matches_actual_projection,
    _supplier_ref_from_source,
    _supplier_refs_from_route_preview,
)


def _first_order_id(payload: Any) -> int | None:
    source = _dict(payload)
    explicit = _int_or_none(
        _first_non_empty(
            source,
            "orderId",
            "order_id",
            "purchaseOrderId",
            "purchase_order_id",
            "id",
        )
    )
    if explicit is not None:
        return explicit
    for row in _list_dicts(source.get("orders")):
        parsed = _int_or_none(
            _first_non_empty(
                row,
                "orderId",
                "order_id",
                "purchaseOrderId",
                "purchase_order_id",
                "id",
            )
        )
        if parsed is not None:
            return parsed
    return None


def _first_order_no(payload: Any) -> str | None:
    source = _dict(payload)
    explicit = _str_or_none(
        _first_non_empty(source, "orderNo", "order_no", "purchaseOrderNo", "purchase_order_no")
    )
    if explicit:
        return explicit
    for row in _list_dicts(source.get("orders")):
        parsed = _str_or_none(
            _first_non_empty(row, "orderNo", "order_no", "purchaseOrderNo", "purchase_order_no")
        )
        if parsed:
            return parsed
    return None


def _route_dispatch_ids(erp_action: dict[str, Any]) -> list[int]:
    ids = [
        _int_or_none(value)
        for value in (
            _first_non_empty(erp_action, "dispatchId", "dispatch_id"),
            _first_non_empty(erp_action, "orderSupplierId", "order_supplier_id"),
        )
    ]
    ids.extend(_int_or_none(value) for value in erp_action.get("dispatchIds") or [])
    return [item for item in ids if item is not None]


def _projection_suppliers_for_route(
    group: dict[str, Any],
    preview: dict[str, Any],
    dispatch_ids: list[int],
    *,
    actual_supplier: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    _ = group
    source_suppliers = _supplier_refs_from_route_preview(preview)
    if actual_supplier is not None:
        filtered = [
            supplier
            for supplier in source_suppliers
            if _supplier_matches_actual_projection(supplier, actual_supplier)
        ]
        source_suppliers = filtered[:1] or [actual_supplier]
    recommended_supplier_id = _int_or_none(
        _first_non_empty(preview, "recommendedSupplierId", "recommended_supplier_id")
    )
    if actual_supplier is None and recommended_supplier_id is not None:
        filtered = [
            supplier
            for supplier in source_suppliers
            if _int_or_none(
                _first_non_empty(
                    supplier,
                    "externalSupplierId",
                    "supplierId",
                    "partnerId",
                    "id",
                )
            )
            == recommended_supplier_id
        ]
        source_suppliers = filtered or [
            {
                "externalSupplierId": recommended_supplier_id,
                "supplierId": recommended_supplier_id,
                "partnerId": recommended_supplier_id,
                "supplierName": _str_or_none(
                    _first_non_empty(
                        preview,
                        "recommendedSupplierName",
                        "recommended_supplier_name",
                    )
                )
                or f"ERP供应商{recommended_supplier_id}",
            }
        ]
    result: list[dict[str, Any]] = []
    for index, supplier in enumerate(source_suppliers, start=1):
        dispatch_id = dispatch_ids[index - 1] if index - 1 < len(dispatch_ids) else None
        result.append(
            {
                **supplier,
                "priorityIndex": _positive_int(
                    supplier.get("priorityIndex")
                    or supplier.get("supplierPriorityIndex")
                    or supplier.get("rank"),
                    index,
                ),
                "dispatchId": dispatch_id,
                "erpDispatchId": dispatch_id,
            }
        )
    return result


def _actual_supplier_for_purchase_projection(
    *,
    order_result: dict[str, Any],
    erp_action: dict[str, Any],
    preview: dict[str, Any],
) -> dict[str, Any] | None:
    sources: list[dict[str, Any]] = []
    sources.extend(_list_dicts(order_result.get("orders")))
    sources.append(_dict(order_result.get("order")))
    sources.extend(_list_dicts(erp_action.get("orders")))
    nested_order = _dict(erp_action.get("order"))
    sources.append(_dict(nested_order.get("order")))
    sources.extend(_list_dicts(nested_order.get("orders")))
    sources.extend(
        [
            order_result,
            erp_action,
            _dict(erp_action.get("awardPayload")),
            _dict(preview.get("decisionPayload")),
            preview,
        ]
    )
    for source in sources:
        supplier = _supplier_ref_from_source(source)
        if supplier is not None:
            return supplier
    return None


def _actual_supplier_payload_fields(actual_supplier: dict[str, Any] | None) -> dict[str, Any]:
    if actual_supplier is None:
        return {}
    supplier_id = _first_non_empty(actual_supplier, "partnerId", "externalSupplierId", "supplierId")
    return {
        "partnerId": supplier_id,
        "supplierId": supplier_id,
        "externalSupplierId": supplier_id,
        "partnerName": _str_or_none(
            _first_non_empty(actual_supplier, "supplierName", "partnerName")
        ),
        "supplierName": _str_or_none(
            _first_non_empty(actual_supplier, "supplierName", "partnerName")
        ),
        "supplierCode": _str_or_none(
            _first_non_empty(actual_supplier, "supplierCode", "partnerCode")
        ),
    }
