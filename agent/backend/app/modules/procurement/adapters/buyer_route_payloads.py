"""采购员拆单 route preview 和投影 payload 适配。"""

from __future__ import annotations

from typing import Any


def _supplier_ids_from_refs(suppliers: list[dict[str, Any]]) -> list[int]:
    supplier_ids: list[int] = []
    seen: set[int] = set()
    for supplier in suppliers:
        supplier_id = _int_or_none(
            _first_non_empty(supplier, "supplierId", "externalSupplierId", "partnerId", "id")
        )
        if supplier_id is None or supplier_id in seen:
            continue
        seen.add(supplier_id)
        supplier_ids.append(supplier_id)
    return supplier_ids


def _supplier_refs_from_route_preview(preview: dict[str, Any]) -> list[dict[str, Any]]:
    source_suppliers = _first_list_dicts(
        preview,
        "candidateSuppliers",
        "candidate_suppliers",
        "supplierRoutes",
        "supplier_routes",
        "suppliers",
    )
    return _normalize_supplier_refs(source_suppliers)


def _supplier_ref_key(supplier: dict[str, Any]) -> str:
    return str(
        _first_non_empty(
            supplier,
            "supplierId",
            "externalSupplierId",
            "partnerId",
            "supplierCode",
            "supplierName",
            "priorityIndex",
        )
        or "supplier"
    )


def _normalize_route_preview(
    preview: dict[str, Any],
    *,
    group_id: int,
    group_no: str | None,
) -> dict[str, Any]:
    decision_payload = _dict(_first_non_empty(preview, "decisionPayload", "decision_payload"))
    candidate_suppliers = _supplier_refs_from_route_preview(preview)
    return {
        **preview,
        "groupId": _first_non_empty(preview, "groupId", "group_id") or group_id,
        "groupNo": _str_or_none(_first_non_empty(preview, "groupNo", "group_no")) or group_no,
        "routeStatus": _str_or_none(_first_non_empty(preview, "routeStatus", "route_status")),
        "priceStatus": _str_or_none(_first_non_empty(preview, "priceStatus", "price_status")),
        "routeReason": _str_or_none(_first_non_empty(preview, "routeReason", "route_reason")),
        "recommendedSupplierId": _first_non_empty(
            preview,
            "recommendedSupplierId",
            "recommended_supplier_id",
        ),
        "recommendedSupplierName": _str_or_none(
            _first_non_empty(preview, "recommendedSupplierName", "recommended_supplier_name")
        ),
        "suggestedPrice": _first_non_empty(preview, "suggestedPrice", "suggested_price"),
        "finalConfirmedPrice": _first_non_empty(
            preview,
            "finalConfirmedPrice",
            "final_confirmed_price",
        ),
        "deliveryDate": _first_non_empty(preview, "deliveryDate", "delivery_date"),
        "pricingMode": _str_or_none(_first_non_empty(preview, "pricingMode", "pricing_mode")),
        "shouldDispatchQuote": bool(
            _first_non_empty(preview, "shouldDispatchQuote", "should_dispatch_quote")
        ),
        "candidateSuppliers": candidate_suppliers,
        "decisionPayload": decision_payload or None,
    }


def _route_blocked_reason(preview: dict[str, Any]) -> str | None:
    return _str_or_none(_first_non_empty(preview, "blockedReason", "blocked_reason"))


def _confirmed_decision_route_preview(
    preview: dict[str, Any],
    *,
    detail_payload: dict[str, Any],
) -> dict[str, Any]:
    supplier_id = _int_or_none(
        _first_non_empty(detail_payload, "supplierId", "supplier_id", "partnerId", "partner_id")
    )
    supplier_name = _str_or_none(
        _first_non_empty(
            detail_payload,
            "supplierName",
            "supplier_name",
            "partnerName",
            "partner_name",
        )
    )
    delivery_date = _first_non_empty(detail_payload, "deliveryDate", "delivery_date")
    pricing_mode = _str_or_none(_first_non_empty(detail_payload, "pricingMode", "pricing_mode"))
    final_price = _first_non_empty(detail_payload, "finalConfirmedPrice", "final_confirmed_price")
    suggested_price = (
        _first_non_empty(detail_payload, "suggestedPrice", "suggested_price") or final_price
    )
    candidate_suppliers = _supplier_refs_from_route_preview(preview) or _normalize_supplier_refs(
        _list_dicts(
            _first_non_empty(
                detail_payload,
                "candidates",
                "candidateSuppliers",
                "candidate_suppliers",
            )
        )
    )
    if supplier_id is not None and not candidate_suppliers:
        candidate_suppliers = [
            {
                "supplierId": supplier_id,
                "externalSupplierId": supplier_id,
                "partnerId": supplier_id,
                "supplierName": supplier_name,
                "priceStatus": "priced",
            }
        ]
    return {
        **preview,
        "routeStatus": "direct_award",
        "route_status": "direct_award",
        "priceStatus": "priced",
        "price_status": "priced",
        "routeReason": "拆单组已完成采购决策，继续生成采购订单并派发供应商接单",
        "route_reason": "拆单组已完成采购决策，继续生成采购订单并派发供应商接单",
        "blockedReason": None,
        "blocked_reason": None,
        "recommendedSupplierId": supplier_id,
        "recommended_supplier_id": supplier_id,
        "recommendedSupplierName": supplier_name,
        "recommended_supplier_name": supplier_name,
        "deliveryDate": delivery_date,
        "delivery_date": delivery_date,
        "pricingMode": pricing_mode,
        "pricing_mode": pricing_mode,
        "suggestedPrice": suggested_price,
        "suggested_price": suggested_price,
        "finalConfirmedPrice": final_price,
        "final_confirmed_price": final_price,
        "shouldDispatchQuote": False,
        "should_dispatch_quote": False,
        "canConfirmDecision": False,
        "can_confirm_decision": False,
        "canCreateOrder": True,
        "can_create_order": True,
        "candidateSuppliers": candidate_suppliers,
        "candidate_suppliers": candidate_suppliers,
        "decisionPayload": {
            "supplierId": supplier_id,
            "supplierName": supplier_name,
            "deliveryDate": delivery_date,
            "pricingMode": pricing_mode,
            "suggestedPrice": suggested_price,
            "finalConfirmedPrice": final_price,
            "pricingRemark": _str_or_none(
                _first_non_empty(detail_payload, "pricingRemark", "pricing_remark")
            )
            or "Agent 识别 ERP 已完成采购决策，跳过重复定标直接下单",
        },
    }


def _decision_payload_from_route(preview: dict[str, Any]) -> dict[str, Any] | None:
    decision_payload = _dict(_first_non_empty(preview, "decisionPayload", "decision_payload"))
    supplier_id = _int_or_none(
        _first_non_empty(
            decision_payload,
            "supplierId",
            "supplier_id",
        )
        or _first_non_empty(preview, "recommendedSupplierId", "recommended_supplier_id")
    )
    delivery_date = _first_non_empty(
        decision_payload,
        "deliveryDate",
        "delivery_date",
    ) or _first_non_empty(preview, "deliveryDate", "delivery_date")
    final_price = _first_non_empty(
        decision_payload,
        "finalConfirmedPrice",
        "final_confirmed_price",
    ) or _first_non_empty(preview, "finalConfirmedPrice", "final_confirmed_price")
    pricing_mode = _str_or_none(
        _first_non_empty(decision_payload, "pricingMode", "pricing_mode")
        or _first_non_empty(preview, "pricingMode", "pricing_mode")
    )
    if (
        supplier_id is None
        or delivery_date in (None, "")
        or final_price in (None, "")
        or not pricing_mode
    ):
        return None
    return {
        "supplierId": supplier_id,
        "supplierName": _str_or_none(
            _first_non_empty(decision_payload, "supplierName", "supplier_name")
            or _first_non_empty(preview, "recommendedSupplierName", "recommended_supplier_name")
        ),
        "deliveryDate": delivery_date,
        "pricingMode": pricing_mode,
        "suggestedPrice": _first_non_empty(
            decision_payload,
            "suggestedPrice",
            "suggested_price",
        )
        or _first_non_empty(preview, "suggestedPrice", "suggested_price")
        or final_price,
        "finalConfirmedPrice": final_price,
        "pricingRemark": _str_or_none(
            _first_non_empty(decision_payload, "pricingRemark", "pricing_remark")
        )
        or "Agent 按 ERP 路由预览确认采购决策",
    }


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


def _already_ordered_route_preview(
    group: dict[str, Any],
    *,
    group_id: int,
    group_no: str | None,
) -> dict[str, Any]:
    order_no = _str_or_none(_first_non_empty(group, "orderNo", "order_no"))
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "routeStatus": "already_ordered",
        "priceStatus": "priced",
        "routeReason": (
            f"ERP 拆单组已生成采购订单 {order_no}，跳过重复询价/派单。"
            if order_no
            else "ERP 拆单组已生成采购订单，跳过重复询价/派单。"
        ),
        "shouldDispatchQuote": False,
    }


def _group_already_ordered(group: dict[str, Any]) -> bool:
    group_status = _str_or_none(_first_non_empty(group, "groupStatus", "group_status"))
    order_no = _str_or_none(_first_non_empty(group, "orderNo", "order_no"))
    order_id = _first_non_empty(group, "orderId", "order_id")
    return group_status == "ordered" or bool(order_no or order_id)


def _normalize_supplier_refs(source_suppliers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, supplier in enumerate(source_suppliers, start=1):
        supplier_id = _int_or_none(
            _first_non_empty(
                supplier,
                "supplierId",
                "supplier_id",
                "externalSupplierId",
                "external_supplier_id",
                "partnerId",
                "partner_id",
                "id",
            )
        )
        supplier_code = _str_or_none(
            _first_non_empty(supplier, "supplierCode", "supplier_code", "code")
        )
        supplier_name = _str_or_none(
            _first_non_empty(supplier, "supplierName", "supplier_name", "name")
        )
        ref = {
            **supplier,
            "supplierId": supplier_id,
            "externalSupplierId": _int_or_none(
                _first_non_empty(
                    supplier,
                    "externalSupplierId",
                    "external_supplier_id",
                    "supplierId",
                    "supplier_id",
                    "partnerId",
                    "partner_id",
                    "id",
                )
            ),
            "partnerId": _int_or_none(
                _first_non_empty(
                    supplier,
                    "partnerId",
                    "partner_id",
                    "externalSupplierId",
                    "external_supplier_id",
                    "supplierId",
                    "supplier_id",
                    "id",
                )
            ),
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "priorityIndex": _positive_int(
                supplier.get("priorityIndex")
                or supplier.get("supplierPriorityIndex")
                or supplier.get("rankNo")
                or supplier.get("rank_no")
                or supplier.get("rank"),
                index,
            ),
        }
        key = _supplier_ref_key(ref)
        if key in seen:
            continue
        seen.add(key)
        result.append(ref)
    return result


def _supplier_ref_from_source(source: dict[str, Any]) -> dict[str, Any] | None:
    supplier_id = _int_or_none(
        _first_non_empty(
            source,
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "externalSupplierId",
            "external_supplier_id",
            "recommendedSupplierId",
            "recommended_supplier_id",
        )
    )
    supplier_code = _str_or_none(
        _first_non_empty(source, "supplierCode", "supplier_code", "partnerCode", "partner_code")
    )
    supplier_name = _str_or_none(
        _first_non_empty(
            source,
            "partnerName",
            "partner_name",
            "supplierName",
            "supplier_name",
            "recommendedSupplierName",
            "recommended_supplier_name",
        )
    )
    if supplier_id is None and not supplier_code and not supplier_name:
        return None
    return {
        "supplierId": supplier_id,
        "externalSupplierId": supplier_id,
        "partnerId": supplier_id,
        "supplierCode": supplier_code,
        "supplierName": supplier_name or supplier_code or f"ERP供应商{supplier_id}",
        "priorityIndex": 1,
    }


def _supplier_matches_actual_projection(
    supplier: dict[str, Any],
    actual_supplier: dict[str, Any],
) -> bool:
    actual_id = _int_or_none(
        _first_non_empty(actual_supplier, "partnerId", "externalSupplierId", "supplierId", "id")
    )
    if actual_id is not None:
        supplier_id = _int_or_none(
            _first_non_empty(supplier, "partnerId", "externalSupplierId", "supplierId", "id")
        )
        if supplier_id == actual_id:
            return True
    actual_code = _str_or_none(_first_non_empty(actual_supplier, "supplierCode", "partnerCode"))
    supplier_code = _str_or_none(_first_non_empty(supplier, "supplierCode", "partnerCode", "code"))
    return bool(actual_code and supplier_code == actual_code)


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _first_list_dicts(source: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    for key in keys:
        rows = _list_dicts(source.get(key))
        if rows:
            return rows
    return []


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}
