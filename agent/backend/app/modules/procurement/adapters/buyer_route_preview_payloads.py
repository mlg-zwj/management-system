"""采购员拆单 route preview payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_route_supplier_refs import (
    _normalize_supplier_refs,
    _supplier_refs_from_route_preview,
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
