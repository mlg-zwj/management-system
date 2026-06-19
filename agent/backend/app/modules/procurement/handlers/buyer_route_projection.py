"""采购员拆单 route action 后的 Agent 投影创建。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from backend.app.modules.procurement.adapters.buyer_route_actions import _route_delivery_date
from backend.app.modules.procurement.adapters.buyer_route_projection_payloads import (
    _actual_supplier_for_purchase_projection,
    _actual_supplier_payload_fields,
    _first_order_id,
    _first_order_no,
    _projection_suppliers_for_route,
    _route_dispatch_ids,
)


async def create_projection_for_route(
    *,
    create_procurement_order: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    default_reply_timeout_minutes: int,
    task: dict[str, Any],
    group: dict[str, Any],
    preview: dict[str, Any],
    order_type: str,
    erp_action: dict[str, Any],
) -> dict[str, Any]:
    group_id = _int_or_none(_first_non_empty(preview, "groupId", "group_id"))
    group_no = _str_or_none(_first_non_empty(preview, "groupNo", "group_no"))
    dispatch_ids = _route_dispatch_ids(erp_action)
    erp_order = erp_action.get("order")
    order_payload = erp_order if isinstance(erp_order, dict) else erp_action
    order_id = _first_order_id(order_payload)
    order_no = _first_order_no(order_payload)
    actual_supplier = (
        _actual_supplier_for_purchase_projection(
            order_result=erp_order if isinstance(erp_order, dict) else {},
            erp_action=erp_action,
            preview=preview,
        )
        if order_type == "purchase"
        else None
    )
    suppliers = _projection_suppliers_for_route(
        group,
        preview,
        dispatch_ids,
        actual_supplier=actual_supplier,
    )
    if not suppliers:
        return {"orders": [], "assignments": []}
    dispatch_key = ",".join(str(item) for item in dispatch_ids) or "pending"
    payload = {
        "requestKey": (
            f"erp-purchase-order:{order_id}:purchase"
            if order_type == "purchase" and order_id is not None
            else f"erp-quote-dispatch:{group_id}:{dispatch_key}"
        ),
        "externalOrderId": str(order_id) if order_id is not None else str(group_id or ""),
        "externalOrderNo": order_no or group_no,
        "orderNo": order_no
        or group_no
        or _str_or_none(task.get("requestNo"))
        or _str_or_none(task.get("orderNo")),
        "requestNo": _str_or_none(task.get("requestNo")) or _str_or_none(task.get("orderNo")),
        "orderType": order_type,
        "priceStatus": "priced" if order_type == "purchase" else "requires_quote",
        "details": _list_dicts(group.get("details")) or _list_dicts(task.get("details")),
        "suppliers": suppliers,
        "deliveryDate": _route_delivery_date(
            group=group,
            preview=preview,
            erp_action=erp_action,
        ),
        **(_actual_supplier_payload_fields(actual_supplier) if order_type == "purchase" else {}),
        "groupId": group_id,
        "groupNo": group_no,
        "routePreview": preview,
        "erpAction": erp_action,
        "quoteTtlHours": _positive_int(group.get("quoteTtlHours"), 24),
        "replyTimeoutMinutes": _positive_int(
            group.get("replyTimeoutMinutes"),
            _positive_int(task.get("replyTimeoutMinutes"), default_reply_timeout_minutes),
        ),
    }
    return await create_procurement_order(payload)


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


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    return None
