"""采购员截单、比价和下单动作的 ERP payload 适配。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from typing import Any

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder


def erp_quote_results_action_payload(
    order: ProcurementPurchaseOrder,
    quote_results: list[dict[str, Any]],
    *,
    now: datetime,
) -> dict[str, Any]:
    group_id = erp_group_id_from_order(order)
    if group_id is None:
        raise ValueError("当前询价订单缺少 ERP 拆单组 ID，不能截单比价。")
    return {
        "eventType": "quote_results_submitted",
        "eventId": quote_action_idempotency_key(order, quote_results),
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": group_id,
        "splitGroupId": group_id,
        "groupNo": erp_group_no_from_order(order),
        "quoteResults": quote_results,
        "detailsWithQuotes": details_with_quotes(
            _dict(order.payload).get("details"),
            quote_results,
        ),
        "submittedAt": now.isoformat(),
        "autoSubmitted": False,
        "message": "采购员截单并提交报价结果。",
    }


def erp_award_action_payload(
    order: ProcurementPurchaseOrder,
    selected_quote: dict[str, Any],
    *,
    now: datetime,
) -> dict[str, Any]:
    group_id = erp_group_id_from_order(order)
    if group_id is None:
        raise ValueError("当前询价订单缺少 ERP 拆单组 ID，不能下单。")
    supplier_id = _int_or_none(
        selected_quote.get("partnerId")
        or selected_quote.get("supplierId")
        or selected_quote.get("externalSupplierId")
    )
    supplier_code = _str_or_none(selected_quote.get("supplierCode"))
    if supplier_id is None:
        raise ValueError("报价缺少 ERP 供应商 ID，不能下单。")
    delivery_date = quote_delivery_date(selected_quote)
    if not delivery_date:
        raise ValueError("报价缺少交期，不能下单。")
    final_price = quote_total_price(selected_quote)
    if final_price is None:
        raise ValueError("报价缺少有效价格，不能下单。")
    supplier_payload = selected_supplier_payload(selected_quote)
    return {
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": group_id,
        "splitGroupId": group_id,
        "groupNo": erp_group_no_from_order(order),
        "supplierId": supplier_id,
        "partnerId": supplier_id,
        "supplierCode": supplier_code,
        "supplierName": selected_quote.get("supplierName"),
        "suppliers": [supplier_payload],
        "selectedSuppliers": [supplier_payload],
        "deliveryDate": delivery_date,
        "pricingMode": "supplier_quote",
        "finalConfirmedPrice": final_price,
        "totalPrice": final_price,
        "pricingRemark": "采购员截单后自动选择有效报价下单。",
        "createOrder": True,
        "message": "采购员截单比价并下单。",
    }


def local_award_payload(
    order: ProcurementPurchaseOrder,
    selected_quote: dict[str, Any],
    *,
    erp_submit_result: dict[str, Any] | None,
    erp_award_result: dict[str, Any] | None,
    now: datetime,
    default_reply_timeout_minutes: int,
) -> dict[str, Any]:
    final_price = quote_total_price(selected_quote)
    delivery_date = quote_delivery_date(selected_quote)
    supplier_payload = selected_supplier_payload(selected_quote)
    erp_award_identity = erp_award_identity_payload(erp_award_result)
    external_order_id = (
        _str_or_none(erp_award_identity.get("erpOrderId")) or order.external_order_id
    )
    return {
        "requestKey": order.request_key,
        "externalOrderId": external_order_id,
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": erp_group_id_from_order(order),
        "groupNo": erp_group_no_from_order(order),
        "supplierId": supplier_payload.get("supplierId"),
        "partnerId": supplier_payload.get("partnerId"),
        "supplierCode": supplier_payload.get("supplierCode"),
        "supplierName": supplier_payload.get("supplierName"),
        "deliveryDate": delivery_date,
        "finalConfirmedPrice": final_price,
        "totalPrice": final_price,
        "replyTimeoutMinutes": _positive_int(
            _dict(order.payload).get("replyTimeoutMinutes"),
            default_reply_timeout_minutes,
        ),
        "details": _list_dicts(_dict(order.payload).get("details")),
        "suppliers": [supplier_payload],
        "selectedQuote": selected_quote,
        **erp_award_identity,
        "erpQuoteSubmit": erp_submit_result,
        "erpAward": erp_award_result,
        "awardedAt": now.isoformat(),
    }


def erp_award_identity_payload(erp_award_result: dict[str, Any] | None) -> dict[str, Any]:
    result = _dict(erp_award_result)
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
        nested = _dict(source.get(nested_key))
        if nested:
            candidates.append(nested)
    order_payload = _dict(source.get("order"))
    for item in _list_dicts(order_payload.get("orders")):
        candidates.append(item)
    for candidate in candidates:
        value = _int_or_none(_first_present(candidate, *keys))
        if value is not None:
            return value
    return None


def quote_total_price(quote: dict[str, Any]) -> float | None:
    explicit = _float_or_none(
        quote.get("finalConfirmedPrice")
        or quote.get("final_confirmed_price")
        or quote.get("totalPrice")
        or quote.get("total_price")
        or quote.get("quoteAmount")
        or quote.get("amount")
    )
    if explicit is not None and explicit > 0:
        return explicit
    total = 0.0
    has_line_price = False
    for line in _list_dicts(quote.get("linePrices")):
        price = _float_or_none(
            line.get("quotedPrice") or line.get("unitPrice") or line.get("price")
        )
        if price is None:
            continue
        total += price
        has_line_price = True
    return total if has_line_price and total > 0 else None


def best_quote_result(quote_results: list[dict[str, Any]]) -> dict[str, Any]:
    priced = [item for item in quote_results if quote_total_price(item) is not None]
    if not priced:
        raise ValueError("当前订单还没有有效报价，不能截单下单。")
    return sorted(
        priced,
        key=lambda item: (
            quote_total_price(item) or float("inf"),
            _str_or_none(item.get("quotedAt")) or "",
        ),
    )[0]


def quote_result_payload(
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    return {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
        "linePrices": _list_dicts(reply.get("linePrices")),
        "deliveryDate": reply.get("deliveryDate"),
        "remark": reply.get("remark"),
        "quotedAt": now.isoformat(),
    }


def supplier_candidate_payload(
    assignment: ProcurementOrderSupplier | None,
) -> dict[str, Any] | None:
    if assignment is None:
        return None
    return {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "supplierPriorityIndex": _dict(assignment.payload).get("supplierPriorityIndex"),
        "status": assignment.status,
    }


def quote_delivery_date(quote: dict[str, Any]) -> str | None:
    delivery_text = _str_or_none(quote.get("deliveryDate") or quote.get("expectedDate"))
    if delivery_text:
        parsed = _date_or_none(delivery_text)
        return parsed.isoformat() if parsed is not None else None
    return None


def selected_supplier_payload(quote: dict[str, Any]) -> dict[str, Any]:
    supplier_id = _int_or_none(
        quote.get("partnerId") or quote.get("supplierId") or quote.get("externalSupplierId")
    )
    return {
        "supplierId": supplier_id,
        "partnerId": supplier_id,
        "externalSupplierId": supplier_id,
        "supplierCode": quote.get("supplierCode"),
        "supplierName": quote.get("supplierName"),
        "priorityIndex": 1,
        "source": "quote_award",
    }


def erp_group_id_from_order(order: ProcurementPurchaseOrder) -> int | None:
    payload = _dict(order.payload)
    erp_payload = _dict(payload.get("erpPayload"))
    sources = [
        payload,
        _dict(payload.get("payload")),
        erp_payload,
        _dict(erp_payload.get("payload")),
        _dict(erp_payload.get("group")),
    ]
    for source in sources:
        value = _int_or_none(
            source.get("erpSplitGroupId")
            or source.get("erpGroupId")
            or source.get("groupId")
            or source.get("splitGroupId")
        )
        if value is not None:
            return value
    return _int_or_none(order.external_order_id)


def erp_group_no_from_order(order: ProcurementPurchaseOrder) -> str | None:
    payload = _dict(order.payload)
    erp_payload = _dict(payload.get("erpPayload"))
    sources = [
        payload,
        _dict(payload.get("payload")),
        erp_payload,
        _dict(erp_payload.get("payload")),
        _dict(erp_payload.get("group")),
    ]
    for source in sources:
        value = _str_or_none(
            source.get("erpSplitGroupNo")
            or source.get("groupNo")
            or source.get("splitGroupNo")
        )
        if value:
            return value
    return None


def quote_action_idempotency_key(
    order: ProcurementPurchaseOrder,
    quote_results: list[dict[str, Any]],
) -> str:
    fingerprint = hashlib.sha256(
        json.dumps(quote_results, sort_keys=True, ensure_ascii=False, default=str).encode(
            "utf-8"
        )
    ).hexdigest()[:16]
    return f"submit_quote_results|{order.id}|{fingerprint}"


def award_action_idempotency_key(payload: dict[str, Any]) -> str:
    parts = [
        "award_supplier_acceptance",
        _str_or_none(payload.get("groupId")),
        _str_or_none(payload.get("supplierId") or payload.get("supplierCode")),
    ]
    return "|".join(item for item in parts if item)


def details_with_quotes(
    details: Any,
    quote_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not isinstance(details, list):
        return []
    quoted_details = []
    for index, detail in enumerate(details, start=1):
        item = _dict(detail)
        item["supplierQuotes"] = [
            {
                "supplierCode": quote.get("supplierCode"),
                "supplierName": quote.get("supplierName"),
                "quotedPrice": line.get("quotedPrice"),
            }
            for quote in quote_results
            for line in _list_dicts(quote.get("linePrices"))
            if _int_or_none(line.get("detailIndex")) == index
        ]
        quoted_details.append(item)
    return quoted_details


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in source and source[key] not in (None, ""):
            return source[key]
    return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def _positive_int(value: Any, default: int) -> int:
    parsed = _int_or_none(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _date_or_none(value: Any) -> date | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    normalized = re.sub(r"[./]", "-", raw)
    normalized = normalized.replace("年", "-").replace("月", "-").replace("日", "")
    for candidate in (raw[:10], raw, normalized[:10], normalized):
        try:
            return date.fromisoformat(candidate)
        except ValueError:
            continue
    return None
