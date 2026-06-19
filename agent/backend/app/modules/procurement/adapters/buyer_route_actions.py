"""采购员拆单发布后的 ERP route action 结果适配。"""

from __future__ import annotations

from typing import Any


def _route_action_count(route_actions: list[dict[str, Any]], *, action: str) -> int:
    return len(
        [
            item
            for item in route_actions
            if item.get("action") == action and item.get("status") == "routed"
        ]
    )


def _procurement_contract_identity_map(
    *,
    task: dict[str, Any],
    erp_split: Any,
    route_previews: list[dict[str, Any]],
    route_actions: list[dict[str, Any]],
    orders: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
) -> dict[str, Any]:
    split_summary = _dict(erp_split)
    split_groups = _list_dicts(split_summary.get("groups"))
    erp_split_group_ids = _unique_ints(
        [
            *[
                _first_non_empty(group, "groupId", "group_id", "erpSplitGroupId", "erpGroupId")
                for group in split_groups
            ],
            *[_first_non_empty(preview, "groupId", "group_id") for preview in route_previews],
            *[_first_non_empty(action, "groupId", "group_id") for action in route_actions],
        ]
    )
    erp_dispatch_ids = _unique_ints(
        [
            *[
                _first_non_empty(
                    assignment,
                    "dispatchId",
                    "erpDispatchId",
                    "orderSupplierId",
                    "order_supplier_id",
                )
                for assignment in assignments
            ],
            *[
                _first_non_empty(
                    _dict(assignment.get("payload")),
                    "dispatchId",
                    "erpDispatchId",
                    "orderSupplierId",
                    "order_supplier_id",
                )
                for assignment in assignments
            ],
            *[
                _first_non_empty(
                    _dict(action.get("erpAction")),
                    "dispatchId",
                    "dispatch_id",
                    "orderSupplierId",
                    "order_supplier_id",
                )
                for action in route_actions
            ],
            *[
                dispatch_id
                for action in route_actions
                for dispatch_id in (_dict(action.get("erpAction")).get("dispatchIds") or [])
            ],
        ]
    )
    erp_order_ids = _unique_ints(
        [
            *[
                _first_non_empty(
                    order,
                    "erpOrderId",
                    "purchaseOrderErpId",
                    "externalOrderId",
                    "orderId",
                    "purchaseOrderId",
                )
                for order in orders
            ],
            *[
                _first_non_empty(
                    _dict(order.get("payload")),
                    "erpOrderId",
                    "purchaseOrderErpId",
                    "externalOrderId",
                    "orderId",
                    "purchaseOrderId",
                )
                for order in orders
            ],
            *[
                _first_non_empty(
                    _dict(action.get("erpAction")),
                    "erpOrderId",
                    "purchaseOrderErpId",
                    "orderId",
                    "purchaseOrderId",
                )
                for action in route_actions
            ],
        ]
    )
    return {
        "agentTaskId": _str_or_none(task.get("id")),
        "erpRequestId": _int_or_none(
            _first_non_empty(task, "externalRequestId", "requestId", "erpRequestId")
        ),
        "erpRequestNo": _str_or_none(_first_non_empty(task, "requestNo", "orderNo")),
        "erpSplitGroupIds": erp_split_group_ids,
        "erpDispatchIds": erp_dispatch_ids,
        "erpOrderIds": erp_order_ids,
        "fieldSources": {
            "erpRequestId": "task.externalRequestId",
            "agentTaskId": "task.id",
            "erpSplitGroupIds": "erpSplit.groups + routePreviews",
            "erpDispatchIds": "Agent assignment projection + ERP route action",
            "erpOrderIds": "Agent order projection + ERP award action",
        },
    }


def _projection_orders(action: dict[str, Any]) -> list[dict[str, Any]]:
    projection = _dict(action.get("projection"))
    orders = _list_dicts(projection.get("orders"))
    if orders:
        return orders
    order = _dict(projection.get("order"))
    return [order] if order else []


def _route_action_error(
    preview: dict[str, Any],
    *,
    action: str,
    message: str,
    status: str = "failed",
) -> dict[str, Any]:
    return {
        "groupId": _first_non_empty(preview, "groupId", "group_id"),
        "groupNo": _str_or_none(_first_non_empty(preview, "groupNo", "group_no")),
        "action": action,
        "status": status,
        "routeStatus": _str_or_none(_first_non_empty(preview, "routeStatus", "route_status")),
        "message": message,
        "projection": {"orders": [], "assignments": []},
    }


def _route_delivery_date(
    *,
    group: dict[str, Any],
    preview: dict[str, Any],
    erp_action: dict[str, Any],
) -> str | None:
    sources = [
        _dict(erp_action.get("order")),
        *_list_dicts(_dict(erp_action.get("order")).get("orders")),
        erp_action,
        _dict(erp_action.get("awardPayload")),
        preview,
        _dict(preview.get("decisionPayload")),
        group,
    ]
    for source in sources:
        value = _str_or_none(
            _first_non_empty(
                source,
                "deliveryDate",
                "delivery_date",
                "expectedDate",
                "expected_date",
                "deliveryDueAt",
                "delivery_due_at",
                "requiredDeliveryDate",
                "required_delivery_date",
            )
        )
        if value:
            return value
    return None


def _award_summary_from_route_action(action: dict[str, Any]) -> dict[str, Any]:
    preview = _dict(action.get("routePreview")) or {}
    projection = _dict(action.get("projection"))
    orders = _projection_orders(action)
    assignments = _list_dicts(projection.get("assignments"))
    first_order = orders[0] if orders else {}
    return {
        "groupId": _first_non_empty(action, "groupId", "group_id"),
        "groupNo": _str_or_none(_first_non_empty(action, "groupNo", "group_no")),
        "supplierId": _first_non_empty(preview, "recommendedSupplierId", "recommended_supplier_id"),
        "supplierName": _str_or_none(
            _first_non_empty(preview, "recommendedSupplierName", "recommended_supplier_name")
        ),
        "finalConfirmedPrice": _first_non_empty(
            preview,
            "finalConfirmedPrice",
            "final_confirmed_price",
        ),
        "order": first_order,
        "assignments": assignments,
        "erpAward": action.get("erpAction"),
    }


def _unique_ints(values: list[Any]) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    for value in values:
        parsed = _int_or_none(value)
        if parsed is None or parsed in seen:
            continue
        result.append(parsed)
        seen.add(parsed)
    return result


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


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}
