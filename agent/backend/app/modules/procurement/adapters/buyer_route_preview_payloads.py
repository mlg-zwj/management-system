"""采购员拆单 route preview payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_route_decision_payloads import (
    _already_ordered_route_preview,
    _confirmed_decision_route_preview,
    _decision_payload_from_route,
    _group_already_ordered,
)
from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_non_empty,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_route_supplier_refs import (
    _supplier_refs_from_route_preview,
)

__all__ = [
    "_already_ordered_route_preview",
    "_confirmed_decision_route_preview",
    "_decision_payload_from_route",
    "_group_already_ordered",
    "_normalize_route_preview",
    "_route_blocked_reason",
]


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
