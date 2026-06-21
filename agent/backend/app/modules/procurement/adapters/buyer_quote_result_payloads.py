"""采购报价结果计算与投影 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementOrderSupplier
from backend.app.modules.procurement.adapters.buyer_quote_payload_utils import (
    date_or_none,
    dict_payload,
    float_or_none,
    int_or_none,
    list_dicts,
    str_or_none,
)


def quote_total_price(quote: dict[str, Any]) -> float | None:
    explicit = float_or_none(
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
    for line in list_dicts(quote.get("linePrices")):
        price = float_or_none(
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
            str_or_none(item.get("quotedAt")) or "",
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
        "linePrices": list_dicts(reply.get("linePrices")),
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
        "supplierPriorityIndex": dict_payload(assignment.payload).get(
            "supplierPriorityIndex"
        ),
        "status": assignment.status,
    }


def quote_delivery_date(quote: dict[str, Any]) -> str | None:
    delivery_text = str_or_none(quote.get("deliveryDate") or quote.get("expectedDate"))
    if delivery_text:
        parsed = date_or_none(delivery_text)
        return parsed.isoformat() if parsed is not None else None
    return None


def details_with_quotes(
    details: Any,
    quote_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not isinstance(details, list):
        return []
    quoted_details = []
    for index, detail in enumerate(details, start=1):
        item = dict_payload(detail)
        item["supplierQuotes"] = [
            {
                "supplierCode": quote.get("supplierCode"),
                "supplierName": quote.get("supplierName"),
                "quotedPrice": line.get("quotedPrice"),
            }
            for quote in quote_results
            for line in list_dicts(quote.get("linePrices"))
            if int_or_none(line.get("detailIndex")) == index
        ]
        quoted_details.append(item)
    return quoted_details
