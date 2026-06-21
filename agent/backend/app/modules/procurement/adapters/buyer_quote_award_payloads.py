"""采购报价截单与定标下单 payload。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters.buyer_quote_payload_utils import (
    dict_payload,
    int_or_none,
    list_dicts,
    positive_int,
    str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_quote_result_payloads import (
    details_with_quotes,
    quote_delivery_date,
    quote_total_price,
)
from backend.app.modules.procurement.adapters.erp_award_identity_payloads import (
    erp_award_identity_payload,
)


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
            dict_payload(order.payload).get("details"),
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
    supplier_id = int_or_none(
        selected_quote.get("partnerId")
        or selected_quote.get("supplierId")
        or selected_quote.get("externalSupplierId")
    )
    supplier_code = str_or_none(selected_quote.get("supplierCode"))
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
        str_or_none(erp_award_identity.get("erpOrderId")) or order.external_order_id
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
        "replyTimeoutMinutes": positive_int(
            dict_payload(order.payload).get("replyTimeoutMinutes"),
            default_reply_timeout_minutes,
        ),
        "details": list_dicts(dict_payload(order.payload).get("details")),
        "suppliers": [supplier_payload],
        "selectedQuote": selected_quote,
        **erp_award_identity,
        "erpQuoteSubmit": erp_submit_result,
        "erpAward": erp_award_result,
        "awardedAt": now.isoformat(),
    }


def selected_supplier_payload(quote: dict[str, Any]) -> dict[str, Any]:
    supplier_id = int_or_none(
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
    payload = dict_payload(order.payload)
    erp_payload = dict_payload(payload.get("erpPayload"))
    sources = [
        payload,
        dict_payload(payload.get("payload")),
        erp_payload,
        dict_payload(erp_payload.get("payload")),
        dict_payload(erp_payload.get("group")),
    ]
    for source in sources:
        value = int_or_none(
            source.get("erpSplitGroupId")
            or source.get("erpGroupId")
            or source.get("groupId")
            or source.get("splitGroupId")
        )
        if value is not None:
            return value
    return int_or_none(order.external_order_id)


def erp_group_no_from_order(order: ProcurementPurchaseOrder) -> str | None:
    payload = dict_payload(order.payload)
    erp_payload = dict_payload(payload.get("erpPayload"))
    sources = [
        payload,
        dict_payload(payload.get("payload")),
        erp_payload,
        dict_payload(erp_payload.get("payload")),
        dict_payload(erp_payload.get("group")),
    ]
    for source in sources:
        value = str_or_none(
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
        str_or_none(payload.get("groupId")),
        str_or_none(payload.get("supplierId") or payload.get("supplierCode")),
    ]
    return "|".join(item for item in parts if item)
