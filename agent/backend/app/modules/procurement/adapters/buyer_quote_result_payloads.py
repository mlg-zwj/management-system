"""采购报价结果计算与投影 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementOrderSupplier
from backend.app.modules.procurement.adapters.buyer_quote_payload_utils import (
    dict_payload,
    float_or_none,
    first_present,
    int_or_none,
    list_dicts,
    str_or_none,
)
from backend.app.modules.procurement.adapters.quote_delivery_payloads import (
    quote_delivery_date,
)


def _quote_line_price(line: dict[str, Any]) -> float | None:
    return float_or_none(
        first_present(line, "quotedPrice", "unitPrice", "price", "quoted_price", "unit_price")
    )


def _quote_line_quantity(line: dict[str, Any]) -> float:
    quantity = float_or_none(
        first_present(line, "quantity", "qty", "orderQuantity", "order_quantity")
    )
    return 1.0 if quantity is None else quantity


def _line_prices_with_quantities(
    line_prices: list[dict[str, Any]],
    details: Any,
) -> list[dict[str, Any]]:
    detail_rows = list_dicts(details)
    enriched: list[dict[str, Any]] = []
    for index, line in enumerate(line_prices, start=1):
        item = dict(line)
        if first_present(item, "quantity", "qty", "orderQuantity", "order_quantity") is None:
            detail_index = int_or_none(item.get("detailIndex")) or index
            if 0 < detail_index <= len(detail_rows):
                quantity = first_present(
                    detail_rows[detail_index - 1],
                    "quantity",
                    "qty",
                    "orderQuantity",
                    "order_quantity",
                )
                if quantity is not None:
                    item["quantity"] = quantity
        enriched.append(item)
    return enriched


def quote_total_price(quote: dict[str, Any]) -> float | None:
    explicit = float_or_none(
        first_present(
            quote,
            "finalConfirmedPrice",
            "final_confirmed_price",
            "totalPrice",
            "total_price",
            "quoteAmount",
            "amount",
        )
    )
    if explicit is not None and explicit > 0:
        return explicit
    total = 0.0
    has_line_price = False
    for line in list_dicts(quote.get("linePrices")):
        price = _quote_line_price(line)
        if price is None:
            continue
        total += price * _quote_line_quantity(line)
        has_line_price = True
    return round(total, 2) if has_line_price and total > 0 else None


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
    details: Any = None,
) -> dict[str, Any]:
    delivery_date = quote_delivery_date(reply)
    line_prices = _line_prices_with_quantities(
        list_dicts(reply.get("linePrices")),
        details,
    )
    total_price = quote_total_price({**reply, "linePrices": line_prices})
    return {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "finalConfirmedPrice": reply.get("finalConfirmedPrice") or total_price,
        "linePrices": line_prices,
        "deliveryDate": delivery_date,
        "deliveryDays": int_or_none(
            reply.get("deliveryDays")
            or reply.get("delivery_days")
            or reply.get("leadTimeDays")
            or reply.get("lead_time_days")
        ),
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
