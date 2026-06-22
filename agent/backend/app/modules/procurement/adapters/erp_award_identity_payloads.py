"""ERP 定标返回身份字段提取。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_quote_payload_utils import (
    dict_payload,
    first_present,
    int_or_none,
    list_dicts,
)


def erp_award_identity_payload(erp_award_result: dict[str, Any] | None) -> dict[str, Any]:
    result = dict_payload(erp_award_result)
    if not result:
        return {}
    order_id = erp_award_value(
        result,
        "orderId",
        "order_id",
        "purchaseOrderId",
        "purchase_order_id",
        "erpOrderId",
        "erp_order_id",
        "existingOrderId",
        "existing_order_id",
    )
    dispatch_id = erp_award_value(
        result,
        "dispatchId",
        "dispatch_id",
        "orderSupplierId",
        "order_supplier_id",
        "erpDispatchId",
        "erp_dispatch_id",
    )
    payload: dict[str, Any] = {}
    if order_id is not None:
        payload["erpOrderId"] = order_id
        payload["purchaseOrderErpId"] = order_id
    if dispatch_id is not None:
        payload["erpDispatchId"] = dispatch_id
        payload["dispatchId"] = dispatch_id
        payload["orderSupplierId"] = dispatch_id
    return payload


def erp_award_value(source: dict[str, Any], *keys: str) -> int | None:
    candidates = [source]
    for nested_key in (
        "erpAward",
        "awardActionResult",
        "erpAwardResult",
        "order",
        "result",
        "data",
        "payload",
    ):
        nested = dict_payload(source.get(nested_key))
        if nested:
            candidates.append(nested)
    order_payload = dict_payload(source.get("order"))
    for item in list_dicts(order_payload.get("orders")):
        candidates.append(item)
    for candidate in candidates:
        value = int_or_none(first_present(candidate, *keys))
        if value is not None:
            return value
    return None
