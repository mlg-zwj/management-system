"""供应商报价交期字段兼容解析。"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from backend.app.modules.procurement.adapters.buyer_quote_payload_utils import (
    date_or_none,
    dict_payload,
    int_or_none,
    str_or_none,
)

QUOTE_DELIVERY_KEYS = (
    "deliveryDate",
    "delivery_date",
    "promisedDeliveryDate",
    "promised_delivery_date",
    "supplierDeliveryDate",
    "supplier_delivery_date",
    "quoteDeliveryDate",
    "quote_delivery_date",
    "expectedDeliveryDate",
    "expected_delivery_date",
    "expectedDate",
    "expected_date",
)


def quote_delivery_date(quote: dict[str, Any]) -> str | None:
    parsed = date_or_none(quote_delivery_text(quote))
    if parsed is not None:
        return parsed.isoformat()
    days = int_or_none(
        _first_present(
            quote,
            "deliveryDays",
            "delivery_days",
            "leadTimeDays",
            "lead_time_days",
            "leadTime",
            "lead_time",
        )
    )
    if days is not None and days >= 0:
        base_date = _quote_base_date(quote)
        if base_date is not None:
            return (base_date + timedelta(days=days)).isoformat()
    return None


def quote_delivery_text(quote: dict[str, Any]) -> str | None:
    for source in _quote_delivery_sources(quote):
        for key in QUOTE_DELIVERY_KEYS:
            value = str_or_none(source.get(key))
            if value:
                return value
    return None


def _quote_delivery_sources(quote: dict[str, Any]) -> list[dict[str, Any]]:
    sources = [quote]
    for key in ("reply", "quote", "payload", "erpPayload", "selectedQuote"):
        nested = dict_payload(quote.get(key))
        if nested:
            sources.append(nested)
    return sources


def _first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _quote_base_date(quote: dict[str, Any]) -> date | None:
    for key in ("quotedAt", "submittedAt", "createdAt"):
        value = str_or_none(quote.get(key))
        if not value:
            continue
        parsed = date_or_none(value)
        if parsed is not None:
            return parsed
    return datetime.now().date()
