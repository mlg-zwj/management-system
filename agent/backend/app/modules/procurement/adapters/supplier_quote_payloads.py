"""供应商报价 payload 构造。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.modules.procurement.adapters import buyer_quote_result_payloads


def supplier_assignment_quote_payload(
    current_payload: Any,
    *,
    reply: dict[str, Any],
    quoted_at: datetime,
) -> dict[str, Any]:
    delivery_date = buyer_quote_result_payloads.quote_delivery_date(reply)
    line_prices = _list_dicts(reply.get("linePrices"))
    final_price = reply.get("finalConfirmedPrice") or buyer_quote_result_payloads.quote_total_price(
        {**reply, "linePrices": line_prices}
    )
    return {
        **_dict(current_payload),
        "finalConfirmedPrice": final_price,
        "linePrices": line_prices,
        "deliveryDate": delivery_date,
        "quotedAt": quoted_at.isoformat(),
        "quote": {
            "finalConfirmedPrice": final_price,
            "linePrices": line_prices,
            "deliveryDate": delivery_date,
            "remark": reply.get("remark"),
            "quotedAt": quoted_at.isoformat(),
        },
    }


def supplier_quote_reply_order_payload(
    current_payload: Any,
    *,
    assignment: Any,
    reply: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    payload = _dict(current_payload)
    quote_result = buyer_quote_result_payloads.quote_result_payload(
        assignment,
        reply,
        now,
        details=payload.get("details"),
    )
    quote_results = _upsert_by_key(
        _list_dicts(payload.get("quoteResults")),
        key="orderSupplierId",
        value=str(assignment.id),
        item=quote_result,
    )
    return {
        **payload,
        "quoteResults": quote_results,
        "detailsWithQuotes": buyer_quote_result_payloads.details_with_quotes(
            payload.get("details"),
            quote_results,
        ),
        "backendReturn": {
            "type": "quote_collected",
            "status": "pending_order_confirmation",
            "message": "供应商报价已回填，等待后端确认是否正式下单。",
            "orderSupplierId": str(assignment.id),
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "updatedAt": now.isoformat(),
        },
        "backendDecision": {
            "type": "quote_collected",
            "status": "pending_order_confirmation",
            "decisionLogic": "blank",
            "updatedAt": now.isoformat(),
        },
    }


def supplier_quote_rejection_record_payload(
    current_payload: Any,
    *,
    assignment: Any,
    now: datetime,
) -> dict[str, Any]:
    payload = _dict(current_payload)
    rejected = _upsert_by_key(
        _list_dicts(payload.get("rejectedQuoteSuppliers")),
        key="orderSupplierId",
        value=str(assignment.id),
        item={
            "orderSupplierId": str(assignment.id),
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "rejectedAt": now.isoformat(),
        },
    )
    return {**payload, "rejectedQuoteSuppliers": rejected}


def supplier_quote_rejection_order_payload(
    current_payload: Any,
    *,
    assignment: Any,
    order_status: str,
    needs_backend_decision: bool,
    now: datetime,
) -> dict[str, Any]:
    payload = _dict(current_payload)
    if needs_backend_decision:
        payload["backendDecision"] = {
            "type": "quote_all_rejected",
            "status": "pending",
            "decisionLogic": "blank",
            "message": "批量询价暂无可用报价，等待后端决定是否继续询价。",
            "updatedAt": now.isoformat(),
        }
    payload["backendReturn"] = {
        "type": "quote_supplier_rejected",
        "status": order_status,
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "updatedAt": now.isoformat(),
    }
    return payload


def quote_results_from_payload(payload: Any) -> list[dict[str, Any]]:
    return _list_dicts(_dict(payload).get("quoteResults"))


def _upsert_by_key(
    rows: list[dict[str, Any]],
    *,
    key: str,
    value: str,
    item: dict[str, Any],
) -> list[dict[str, Any]]:
    next_rows = []
    inserted = False
    for row in rows:
        if str(row.get(key)) == value:
            next_rows.append(item)
            inserted = True
        else:
            next_rows.append(row)
    if not inserted:
        next_rows.append(item)
    return next_rows


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
