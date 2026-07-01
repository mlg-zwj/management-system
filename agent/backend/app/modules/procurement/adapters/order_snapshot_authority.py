"""ERP authority checks for Agent-side procurement order projections."""

from __future__ import annotations

import asyncio
import re
from typing import Any

import httpx

from backend.app.modules.procurement.adapters.order_payload_utils import (
    _dict,
    _float_or_none,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    erp_page_rows,
    erp_order_snapshot_request,
    first_erp_order,
    merge_erp_purchase_order_snapshot,
)
from backend.app.modules.procurement.adapters.split_group_categories import (
    normalize_split_groups_categories,
)
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


class ErpAuthorityLookupFailed(RuntimeError):
    """Raised when ERP authority data cannot be read."""


async def authoritative_purchase_order_payloads(
    client: ProcurementApiClient,
) -> list[dict[str, Any]]:
    design_orders = await fetch_erp_design_orders(client)
    design_lookup = erp_design_order_lookup(design_orders)
    purchase_order_payloads = await fetch_erp_purchase_order_payloads(client, design_orders)
    purchase_order_keys = {
        key
        for payload in purchase_order_payloads
        for key in _payload_order_identity_keys(payload)
    }
    result: list[dict[str, Any]] = []
    for split_row in await fetch_erp_split_requests(client):
        if not erp_request_stage_row_is_active(split_row):
            continue
        split_detail = await fetch_erp_split_detail(client, split_row)
        design_order = matching_design_order(design_lookup, split_row, split_detail)
        result.append(erp_split_request_payload(split_row, split_detail, design_order))
    for decision_row in await fetch_erp_decision_rows(client):
        if not erp_request_stage_row_is_active(decision_row):
            continue
        order_keys = _purchase_order_identity_keys(decision_row)
        if order_keys and purchase_order_keys.intersection(order_keys):
            continue
        decision_detail = await fetch_erp_decision_detail(client, decision_row)
        design_order = matching_design_order(design_lookup, decision_row, decision_detail)
        result.append(erp_decision_group_payload(decision_row, decision_detail, design_order))
    result.extend(purchase_order_payloads)
    return result


async def fetch_erp_purchase_order_payloads(
    client: ProcurementApiClient,
    design_orders: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for design_order in design_orders:
        if not erp_design_order_is_active(design_order):
            continue
        if not erp_design_order_has_purchase_orders(design_order):
            continue
        purchase_orders = await fetch_erp_purchase_orders_for_design_order(client, design_order)
        for purchase_order in purchase_orders:
            if not erp_purchase_order_is_active(purchase_order):
                continue
            purchase_order = await enrich_erp_purchase_order_header(client, purchase_order)
            details = await fetch_erp_purchase_order_details(client, purchase_order)
            result.append(erp_purchase_order_payload(design_order, purchase_order, details))
    return result


async def fetch_erp_split_requests(client: ProcurementApiClient) -> list[dict[str, Any]]:
    response = await _erp_call(client.list_split_requests)
    return erp_rows(response)


async def fetch_erp_split_detail(
    client: ProcurementApiClient,
    split_row: dict[str, Any],
) -> dict[str, Any]:
    request_id = _int_or_none(_field(split_row, "requestId", "request_id", "id"))
    if request_id is None:
        return {}
    response = await _erp_call(client.get_split_detail, request_id)
    return erp_data_object(response)


async def fetch_erp_decision_rows(client: ProcurementApiClient) -> list[dict[str, Any]]:
    response = await _erp_call(client.list_decisions)
    return erp_rows(response)


async def fetch_erp_decision_detail(
    client: ProcurementApiClient,
    decision_row: dict[str, Any],
) -> dict[str, Any]:
    group_id = _int_or_none(_field(decision_row, "groupId", "group_id", "id"))
    if group_id is None:
        return {}
    response = await _erp_call(client.get_decision, group_id)
    return erp_data_object(response)


async def fetch_erp_design_orders(client: ProcurementApiClient) -> list[dict[str, Any]]:
    first_page = await _erp_call(client.list_design_orders, pageNum=1, pageSize=200)
    rows = erp_rows(first_page)
    total = _int_or_none(first_page.get("total") or _dict(first_page.get("page")).get("total"))
    page_size = _int_or_none(first_page.get("pageSize") or first_page.get("page_size")) or 200
    if total is None or total <= len(rows):
        return rows
    page_count = max(1, (total + page_size - 1) // page_size)
    for page_num in range(2, page_count + 1):
        page = await _erp_call(client.list_design_orders, pageNum=page_num, pageSize=page_size)
        rows.extend(erp_rows(page))
    return rows


async def fetch_erp_purchase_orders_for_design_order(
    client: ProcurementApiClient,
    design_order: dict[str, Any],
) -> list[dict[str, Any]]:
    request_id = _int_or_none(_field(design_order, "requestId", "request_id", "id"))
    request_no = _str_or_none(_field(design_order, "requestNo", "request_no", "orderNo", "order_no"))
    requests: list[dict[str, Any]] = []
    if request_id is not None:
        requests.append({"requestId": request_id})
    if request_no:
        requests.append({"requestNo": request_no})
    seen_order_keys: set[str] = set()
    result: list[dict[str, Any]] = []
    for params in requests:
        response = await _erp_call(client.list_orders, **params, pageNum=1, pageSize=200)
        for row in erp_rows(response):
            key = _purchase_order_identity(row)
            if key and key in seen_order_keys:
                continue
            if key:
                seen_order_keys.add(key)
            result.append(row)
        if result:
            break
    return result


async def fetch_erp_purchase_order_details(
    client: ProcurementApiClient,
    purchase_order: dict[str, Any],
) -> list[dict[str, Any]]:
    order_id = _int_or_none(_field(purchase_order, "id", "orderId", "order_id", "purchaseOrderId", "purchase_order_id"))
    if order_id is None:
        return []
    response = await _erp_call(client.list_order_details, order_id)
    return erp_rows(response)


async def enrich_erp_purchase_order_header(
    client: ProcurementApiClient,
    purchase_order: dict[str, Any],
) -> dict[str, Any]:
    if erp_purchase_order_has_supplier(purchase_order) or not hasattr(client, "get_order"):
        return purchase_order
    order_id = _int_or_none(
        _field(purchase_order, "id", "orderId", "order_id", "purchaseOrderId", "purchase_order_id")
    )
    if order_id is None:
        return purchase_order
    try:
        detail = await fetch_erp_purchase_order_header(client, order_id)
    except ErpAuthorityLookupFailed:
        return purchase_order
    if not detail:
        return purchase_order
    return {**purchase_order, **detail}


async def fetch_erp_purchase_order_header(
    client: ProcurementApiClient,
    order_id: int,
) -> dict[str, Any]:
    response = await _erp_call(client.get_order, order_id)
    return erp_data_object(response)


async def attach_authority_snapshot(
    order_payload: dict[str, Any],
    client: ProcurementApiClient | None,
) -> tuple[bool, bool]:
    if client is None:
        return True, False
    request = erp_order_snapshot_request(order_payload)
    lookup_failed = False
    terminal_erp_record = False
    if request is not None:
        try:
            response = await asyncio.to_thread(client.query_procurement, request)
        except (ProcurementApiError, ValueError, httpx.HTTPError):
            response = {}
            lookup_failed = True
        erp_order = first_erp_order(response)
        if erp_order:
            if erp_purchase_order_is_active(erp_order):
                merge_erp_purchase_order_snapshot(order_payload, erp_order)
                return True, lookup_failed
            terminal_erp_record = True
    if lookup_failed or terminal_erp_record:
        return False, lookup_failed
    erp_design_order = await fetch_erp_design_order_snapshot(client, order_payload)
    if erp_design_order and erp_design_order_is_active(erp_design_order):
        merge_erp_design_order_snapshot(order_payload, erp_design_order)
        return True, False
    return False, False


async def fetch_erp_design_order_snapshot(
    client: ProcurementApiClient,
    order_payload: dict[str, Any],
) -> dict[str, Any] | None:
    for keyword in design_order_keywords(order_payload):
        try:
            response = await asyncio.to_thread(
                client.list_design_orders,
                keyword=keyword,
                pageNum=1,
                pageSize=1,
            )
        except (ProcurementApiError, ValueError, httpx.HTTPError):
            return None
        design_order = first_erp_design_order(response)
        if design_order:
            return design_order
    return None


def first_erp_design_order(response: dict[str, Any]) -> dict[str, Any] | None:
    sources = [response, _dict(response.get("data"))]
    for source in sources:
        direct = _dict(source.get("designOrder") or source.get("order"))
        if direct:
            return direct
        rows = _list_dicts(source.get("rows") or source.get("items") or source.get("records"))
        if rows:
            return rows[0]
    return None


def merge_erp_design_order_snapshot(
    order_payload: dict[str, Any],
    erp_design_order: dict[str, Any],
) -> None:
    payload = _dict(order_payload.get("payload"))
    payload["erpDesignOrder"] = dict(erp_design_order)
    payload["erpEvidence"] = "design_order"
    order_payload["payload"] = payload
    order_payload["erpDesignOrder"] = dict(erp_design_order)


def erp_split_request_payload(
    split_row: dict[str, Any],
    split_detail: dict[str, Any],
    design_order: dict[str, Any] | None,
) -> dict[str, Any]:
    request_id = _str_or_none(
        _field(split_row, "requestId", "request_id", "id")
        or _field(split_detail, "requestId", "request_id")
        or _field(design_order or {}, "id", "requestId", "request_id")
    )
    request_no = _str_or_none(
        _field(split_row, "requestNo", "request_no")
        or _field(split_detail, "requestNo", "request_no")
        or _field(design_order or {}, "requestNo", "request_no", "orderNo", "order_no")
    )
    mold_no = _str_or_none(
        _field(split_row, "moldNo", "mold_no")
        or _field(split_detail, "moldNo", "mold_no")
        or _field(design_order or {}, "moldNo", "mold_no")
    )
    details = _list_dicts(split_detail.get("pendingDetails") or split_detail.get("details"))
    groups = split_groups_from_split_detail(split_detail, details)
    order_key = request_id or request_no or _str_or_none(_field(split_row, "id")) or "pending-split"
    payload = {
        **split_row,
        **{key: value for key, value in split_detail.items() if key not in {"groups", "pendingDetails", "details"}},
        "orderNo": request_no,
        "requestNo": request_no,
        "moldNo": mold_no,
        "details": details,
        "pendingDetails": details,
        "splitGroups": groups,
        "detailCount": len(details) or _int_or_none(_field(split_row, "pendingDetailCount", "pending_detail_count")),
        "itemCount": len(details) or _int_or_none(_field(split_row, "pendingDetailCount", "pending_detail_count")),
        "totalQuantity": _field(split_row, "quantity", "totalQuantity", "total_quantity"),
        "erpPayload": {
            **split_row,
            "splitDetail": split_detail,
            "designOrder": design_order,
            "progressSnapshot": split_row,
        },
        "erpProgress": split_row,
        "erpDesignOrder": design_order,
        "erpEvidence": "purchase_request",
    }
    return {
        "id": f"erp:split:{order_key}",
        "requestKey": f"erp:{request_id or request_no or order_key}",
        "externalOrderId": request_id,
        "orderNo": request_no or f"PR-{order_key}",
        "requestNo": request_no,
        "orderType": "erp_purchase_request",
        "priceStatus": "pending_split",
        "businessStage": "split",
        "status": "pending_split",
        "payload": payload,
        "erpProgress": split_row,
        "assignments": [],
        "createdAt": _str_or_none(_field(split_row, "createdAt", "created_at", "expectedDate", "expected_date")),
    }


def erp_decision_group_payload(
    decision_row: dict[str, Any],
    decision_detail: dict[str, Any],
    design_order: dict[str, Any] | None,
) -> dict[str, Any]:
    group_id = _str_or_none(_field(decision_row, "groupId", "group_id", "id") or _field(decision_detail, "groupId", "group_id"))
    group_no = _str_or_none(_field(decision_row, "groupNo", "group_no") or _field(decision_detail, "groupNo", "group_no"))
    order_id = _str_or_none(_field(decision_row, "orderId", "order_id") or _field(decision_detail, "orderId", "order_id"))
    order_no = _str_or_none(_field(decision_row, "orderNo", "order_no") or _field(decision_detail, "orderNo", "order_no"))
    request_id = _str_or_none(
        _field(decision_row, "requestId", "request_id")
        or _field(decision_detail, "requestId", "request_id")
        or _field(design_order or {}, "id", "requestId", "request_id")
    )
    request_no = _str_or_none(
        _field(decision_row, "requestNo", "request_no")
        or _field(decision_detail, "requestNo", "request_no")
        or _field(design_order or {}, "requestNo", "request_no", "orderNo", "order_no")
    )
    mold_no = _str_or_none(
        _field(decision_row, "moldNo", "mold_no")
        or _field(decision_detail, "moldNo", "mold_no")
        or _field(design_order or {}, "moldNo", "mold_no")
    )
    display_no = order_no or group_no or request_no
    details = normalize_decision_details(_list_dicts(decision_detail.get("details")), decision_row, decision_detail)
    group_payload = decision_group_snapshot(decision_row, decision_detail, details)
    status = "awaiting_supplier_acceptance" if order_no else decision_group_status(decision_row, decision_detail)
    payload = {
        **decision_row,
        **{key: value for key, value in decision_detail.items() if key not in {"details", "candidates"}},
        "orderNo": display_no,
        "requestNo": request_no,
        "moldNo": mold_no,
        "details": details,
        "splitGroups": [group_payload],
        "detailCount": len(details) or _int_or_none(_field(decision_row, "detailCount", "detail_count")),
        "itemCount": len(details) or _int_or_none(_field(decision_row, "detailCount", "detail_count")),
        "totalQuantity": _field(decision_row, "totalQuantity", "total_quantity") or _field(decision_detail, "totalQuantity", "total_quantity"),
        "erpPayload": {
            **decision_row,
            "decisionDetail": decision_detail,
            "designOrder": design_order,
            "progressSnapshot": decision_row,
        },
        "erpProgress": decision_row,
        "erpDesignOrder": design_order,
        "erpEvidence": "purchase_order" if order_no else "split_group",
    }
    return {
        "id": f"erp:decision:{order_id or group_id or group_no or display_no}",
        "requestKey": f"erp:{request_id or request_no or group_id or group_no}",
        "externalOrderId": order_id or group_id,
        "orderNo": display_no or f"PG-{group_id}",
        "requestNo": request_no,
        "orderType": "erp_purchase_order" if order_no else "erp_decision_group",
        "priceStatus": "awarded" if order_no else "pending_decision",
        "businessStage": "purchase" if order_no else "decision",
        "status": status,
        "payload": payload,
        "erpProgress": decision_row,
        "assignments": erp_decision_group_assignments(decision_row, decision_detail, group_id=group_id, status=status),
        "createdAt": _str_or_none(_field(decision_row, "deliveryDate", "delivery_date", "createdAt", "created_at")),
    }


def erp_purchase_order_is_active(erp_order: dict[str, Any]) -> bool:
    if _int_or_none(erp_order.get("isDeleted") or erp_order.get("is_deleted")) == 1:
        return False
    return status_is_active(erp_order.get("status"))


def erp_design_order_is_active(erp_design_order: dict[str, Any]) -> bool:
    if _int_or_none(erp_design_order.get("isDeleted") or erp_design_order.get("is_deleted")) == 1:
        return False
    for key in ("approvalStatus", "approval_status", "currentStageCode", "current_stage_code"):
        value = (_str_or_none(erp_design_order.get(key)) or "").strip().lower()
        if value in {"cancelled", "canceled", "deleted", "rejected", "not_found"}:
            return False
    return status_is_active(erp_design_order.get("status"))


def status_is_active(value: Any) -> bool:
    status = _str_or_none(value)
    if status is None:
        return True
    return status.strip().lower() not in {"4", "cancelled", "canceled", "deleted", "rejected", "not_found"}


def erp_design_order_has_purchase_orders(erp_design_order: dict[str, Any]) -> bool:
    count = _int_or_none(_field(erp_design_order, "purchaseOrderCount", "purchase_order_count"))
    if count is None:
        return True
    return count > 0


def erp_request_stage_row_is_active(row: dict[str, Any]) -> bool:
    if _int_or_none(row.get("isDeleted") or row.get("is_deleted")) == 1:
        return False
    for key in ("approvalStatus", "approval_status", "currentStageCode", "current_stage_code", "groupStatus", "group_status"):
        value = (_str_or_none(row.get(key)) or "").strip().lower()
        if value in {"cancelled", "canceled", "deleted", "rejected", "not_found"}:
            return False
    return status_is_active(row.get("status"))


def erp_design_order_lookup(design_orders: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for design_order in design_orders:
        for key in request_identity_keys(design_order):
            lookup.setdefault(key, design_order)
    return lookup


def matching_design_order(
    lookup: dict[str, dict[str, Any]],
    *records: dict[str, Any] | None,
) -> dict[str, Any] | None:
    for record in records:
        for key in request_identity_keys(record or {}):
            match = lookup.get(key)
            if match is not None:
                return match
    return None


def request_identity_keys(record: dict[str, Any]) -> set[str]:
    values = [
        _field(record, "requestId", "request_id"),
        _field(record, "id") if _field(record, "requestNo", "request_no", "orderNo", "order_no") else None,
        _field(record, "requestNo", "request_no", "purchaseRequestNo", "purchase_request_no"),
    ]
    return {_identity_key(value) for value in values if _identity_key(value)}


def split_groups_from_split_detail(
    split_detail: dict[str, Any],
    details: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    groups = _list_dicts(split_detail.get("groups") or split_detail.get("splitGroups") or split_detail.get("split_groups"))
    normalized = normalize_split_groups_categories(groups, details=details) if groups else []
    return [split_group_with_details(group, details) for group in normalized]


def split_group_with_details(
    group: dict[str, Any],
    details: list[dict[str, Any]],
) -> dict[str, Any]:
    group_details = _list_dicts(group.get("details"))
    if group_details:
        return group
    matched_details = split_group_matching_details(group, details)
    if not matched_details and len(details) > 0:
        matched_details = details if not split_group_has_detail_selector(group) else []
    if not matched_details:
        return group
    return {
        **group,
        "details": matched_details,
        "detailCount": _int_or_none(_field(group, "detailCount", "detail_count"))
        or len(matched_details),
    }


def split_group_matching_details(
    group: dict[str, Any],
    details: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    indexes = split_group_detail_indexes(group, len(details))
    if not indexes:
        detail_index_by_id = {
            key: index
            for index, detail in enumerate(details)
            for key in request_detail_identity_keys(detail)
        }
        for detail_id in split_group_detail_ids(group):
            index = detail_index_by_id.get(_identity_key(detail_id) or "")
            if index is not None and index not in indexes:
                indexes.append(index)
    return [details[index] for index in indexes if 0 <= index < len(details)]


def split_group_detail_indexes(group: dict[str, Any], detail_count: int) -> list[int]:
    indexes: list[int] = []
    value = group.get("detailIndexes") or group.get("detail_indexes")
    if not isinstance(value, list):
        return indexes
    for item in value:
        index = _int_or_none(item)
        if index is not None and 0 <= index < detail_count and index not in indexes:
            indexes.append(index)
    return indexes


def split_group_detail_ids(group: dict[str, Any]) -> list[Any]:
    for key in ("detailIds", "requestDetailIds", "detail_ids", "request_detail_ids"):
        value = group.get(key)
        if isinstance(value, list) and value:
            return value
    return []


def split_group_has_detail_selector(group: dict[str, Any]) -> bool:
    return bool(split_group_detail_indexes(group, 1_000_000) or split_group_detail_ids(group))


def request_detail_identity_keys(detail: dict[str, Any]) -> set[str]:
    values = [
        _field(detail, "requestDetailId", "request_detail_id", "detailId", "detail_id", "id"),
    ]
    return {key for value in values for key in [_identity_key(value)] if key}


def normalize_decision_details(
    details: list[dict[str, Any]],
    decision_row: dict[str, Any],
    decision_detail: dict[str, Any],
) -> list[dict[str, Any]]:
    request_no = _str_or_none(_field(decision_detail, "requestNo", "request_no") or _field(decision_row, "requestNo", "request_no"))
    mold_no = _str_or_none(_field(decision_detail, "moldNo", "mold_no") or _field(decision_row, "moldNo", "mold_no"))
    group_no = _str_or_none(_field(decision_detail, "groupNo", "group_no") or _field(decision_row, "groupNo", "group_no"))
    order_no = _str_or_none(_field(decision_detail, "orderNo", "order_no") or _field(decision_row, "orderNo", "order_no")) or group_no
    normalized: list[dict[str, Any]] = []
    for detail in details:
        quantity = _field(detail, "quantity", "groupQuantity", "group_quantity", "qty")
        normalized.append(
            {
                **detail,
                "quantity": quantity,
                "orderNo": _field(detail, "orderNo", "order_no") or order_no,
                "requestNo": _field(detail, "requestNo", "request_no") or request_no,
                "moldNo": _field(detail, "moldNo", "mold_no") or mold_no,
                "groupNo": _field(detail, "groupNo", "group_no") or group_no,
            }
        )
    return normalized


def decision_group_snapshot(
    decision_row: dict[str, Any],
    decision_detail: dict[str, Any],
    details: list[dict[str, Any]],
) -> dict[str, Any]:
    group_id = _field(decision_detail, "groupId", "group_id") or _field(decision_row, "groupId", "group_id", "id")
    group_no = _field(decision_detail, "groupNo", "group_no") or _field(decision_row, "groupNo", "group_no")
    candidates = _list_dicts(decision_detail.get("candidates") or decision_detail.get("candidateSuppliers"))
    detail_ids = [
        int(value)
        for detail in details
        for value in [_int_or_none(_field(detail, "requestDetailId", "request_detail_id", "detailId", "detail_id", "id"))]
        if value is not None
    ]
    return {
        **decision_row,
        **{key: value for key, value in decision_detail.items() if key not in {"details", "candidates"}},
        "groupId": group_id,
        "group_id": group_id,
        "groupNo": group_no,
        "group_no": group_no,
        "details": details,
        "detailIds": detail_ids,
        "candidateSuppliers": candidates,
        "detailCount": len(details) or _field(decision_row, "detailCount", "detail_count"),
        "totalQuantity": _field(decision_row, "totalQuantity", "total_quantity") or _field(decision_detail, "totalQuantity", "total_quantity"),
    }


def decision_group_status(decision_row: dict[str, Any], decision_detail: dict[str, Any]) -> str:
    status = (
        _str_or_none(_field(decision_detail, "groupStatus", "group_status"))
        or _str_or_none(_field(decision_row, "groupStatus", "group_status"))
        or _str_or_none(_field(decision_detail, "currentStageCode", "current_stage_code"))
        or _str_or_none(_field(decision_row, "currentStageCode", "current_stage_code"))
    )
    if not status:
        return "pending_decision"
    normalized = status.strip().lower()
    if normalized in {"ordered", "order_created", "decision_confirmed"}:
        return "awaiting_supplier_acceptance"
    if normalized in {"inquiry_sent", "quote_pending", "quote_collecting"}:
        return "quote_collecting"
    return status


def erp_decision_group_assignments(
    decision_row: dict[str, Any],
    decision_detail: dict[str, Any],
    *,
    group_id: str | None,
    status: str,
) -> list[dict[str, Any]]:
    supplier_records = [decision_detail, decision_row, *_supplier_queue_records(decision_detail), *_supplier_queue_records(decision_row)]
    return [
        assignment
        for index, source in enumerate(supplier_records)
        for assignment in [
            erp_supplier_assignment_payload(
                source,
                order_key=f"decision:{group_id or 'group'}",
                purchase_order_id=f"erp:decision:{group_id or 'group'}",
                fallback_status=status,
                fallback_priority=index + 1,
            )
        ]
        if assignment is not None
    ][:1]


def erp_purchase_order_payload(
    design_order: dict[str, Any],
    purchase_order: dict[str, Any],
    details: list[dict[str, Any]],
) -> dict[str, Any]:
    order_id = _str_or_none(_field(purchase_order, "id", "orderId", "order_id", "purchaseOrderId", "purchase_order_id"))
    order_no = _str_or_none(_field(purchase_order, "orderNo", "order_no"))
    request_id = _str_or_none(_field(purchase_order, "requestId", "request_id") or _field(design_order, "id", "requestId", "request_id"))
    request_no = _str_or_none(
        _field(purchase_order, "requestNo", "request_no")
        or _field(design_order, "requestNo", "request_no", "orderNo", "order_no")
    )
    mold_no = _str_or_none(_field(purchase_order, "moldNo", "mold_no") or _field(design_order, "moldNo", "mold_no"))
    supplier_name = _str_or_none(_field(purchase_order, "partnerName", "partner_name", "supplierName", "supplier_name"))
    supplier_code = _str_or_none(_field(purchase_order, "partnerCode", "partner_code", "supplierCode", "supplier_code"))
    status = erp_purchase_order_status(purchase_order)
    order_key = order_id or order_no or f"{request_no or 'request'}:{len(details)}"
    detail_payload = normalize_erp_purchase_order_details(details, purchase_order, design_order)
    total_amount = purchase_order_total_amount(purchase_order, detail_payload)
    erp_payload = {
        **purchase_order,
        "orderNo": order_no,
        "requestNo": request_no,
        "moldNo": mold_no,
        "totalAmount": total_amount,
        "finalConfirmedPrice": total_amount,
        "designOrder": design_order,
        "progressSnapshot": purchase_order,
    }
    payload = {
        **purchase_order,
        "orderNo": order_no,
        "requestNo": request_no,
        "moldNo": mold_no,
        "details": detail_payload,
        "detailCount": len(detail_payload) or _int_or_none(_field(design_order, "itemCount", "item_count")),
        "itemCount": len(detail_payload) or _int_or_none(_field(design_order, "itemCount", "item_count")),
        "totalQuantity": purchase_order_total_quantity(purchase_order, detail_payload),
        "totalAmount": total_amount,
        "finalConfirmedPrice": total_amount,
        "deliveryQuantity": purchase_order_delivery_quantity(purchase_order, detail_payload),
        "erpPayload": erp_payload,
        "erpProgress": purchase_order,
        "erpDesignOrder": design_order,
        "erpEvidence": "purchase_order",
    }
    return {
        "id": f"erp:{order_key}",
        "requestKey": f"erp:{request_id or request_no or order_key}",
        "externalOrderId": order_id,
        "orderNo": order_no or f"PO-{order_key}",
        "requestNo": request_no,
        "orderType": _str_or_none(_field(purchase_order, "orderType", "order_type")) or "erp_purchase_order",
        "priceStatus": "awarded",
        "businessStage": "purchase",
        "status": status,
        "payload": payload,
        "erpProgress": purchase_order,
        "assignments": erp_purchase_order_assignments(
            purchase_order,
            order_key=order_key,
            supplier_name=supplier_name,
            supplier_code=supplier_code,
            status=status,
            total_amount=total_amount,
        ),
        "createdAt": _str_or_none(_field(purchase_order, "createdAt", "created_at", "orderDate", "order_date")),
    }


def normalize_erp_purchase_order_details(
    details: list[dict[str, Any]],
    purchase_order: dict[str, Any],
    design_order: dict[str, Any],
) -> list[dict[str, Any]]:
    order_no = _str_or_none(_field(purchase_order, "orderNo", "order_no"))
    request_no = _str_or_none(
        _field(purchase_order, "requestNo", "request_no")
        or _field(design_order, "requestNo", "request_no", "orderNo", "order_no")
    )
    mold_no = _str_or_none(_field(purchase_order, "moldNo", "mold_no") or _field(design_order, "moldNo", "mold_no"))
    normalized: list[dict[str, Any]] = []
    for detail in details:
        normalized.append(
            {
                **detail,
                "orderNo": _field(detail, "orderNo", "order_no") or order_no,
                "requestNo": _field(detail, "requestNo", "request_no") or request_no,
                "moldNo": _field(detail, "moldNo", "mold_no") or mold_no,
            }
        )
    return fill_purchase_order_detail_amounts(
        normalized,
        total_amount=purchase_order_direct_total_amount(purchase_order),
    )


def fill_purchase_order_detail_amounts(
    details: list[dict[str, Any]],
    *,
    total_amount: float | int | None,
) -> list[dict[str, Any]]:
    if not details or total_amount is None or total_amount <= 0:
        return details
    missing_indexes: list[int] = []
    existing_total = 0.0
    for index, detail in enumerate(details):
        total_price = purchase_order_detail_total_amount(detail)
        unit_price = purchase_order_detail_unit_price(detail)
        if (total_price is None or total_price == 0) and unit_price is not None and unit_price > 0:
            quantity = purchase_order_detail_quantity(detail)
            total_price = round(unit_price * quantity, 2)
        if total_price is None or (total_price == 0 and (unit_price is None or unit_price == 0)):
            missing_indexes.append(index)
            continue
        existing_total += float(total_price)
        if unit_price is None:
            quantity = purchase_order_detail_quantity(detail)
            detail["unitPrice"] = round(float(total_price) / quantity, 6) if quantity else total_price
            detail["unit_price"] = detail["unitPrice"]
        detail["totalPrice"] = total_price
        detail["total_price"] = total_price
    remaining_amount = round(float(total_amount) - existing_total, 2)
    if not missing_indexes or remaining_amount <= 0:
        return details
    total_quantity = sum(purchase_order_detail_quantity(details[index]) for index in missing_indexes)
    allocated_amount = 0.0
    for position, index in enumerate(missing_indexes):
        detail = details[index]
        quantity = purchase_order_detail_quantity(detail)
        if position == len(missing_indexes) - 1:
            line_total = round(remaining_amount - allocated_amount, 2)
        else:
            line_total = round(remaining_amount * quantity / total_quantity, 2) if total_quantity else 0
            allocated_amount = round(allocated_amount + line_total, 2)
        unit_price = round(line_total / quantity, 6) if quantity else line_total
        detail["unitPrice"] = unit_price
        detail["unit_price"] = unit_price
        detail["totalPrice"] = line_total
        detail["total_price"] = line_total
    return details


def purchase_order_detail_quantity(detail: dict[str, Any]) -> float:
    quantity = _float_or_none(_field(detail, "quantity", "qty", "orderQuantity", "order_quantity"))
    return quantity if quantity and quantity > 0 else 1.0


def purchase_order_detail_unit_price(detail: dict[str, Any]) -> float | None:
    return _float_or_none(_field(detail, "unitPrice", "unit_price", "price"))


def purchase_order_detail_total_amount(detail: dict[str, Any]) -> float | None:
    return _float_or_none(_field(detail, "totalPrice", "total_price", "lineAmount", "line_amount", "amount"))


def erp_purchase_order_assignments(
    purchase_order: dict[str, Any],
    *,
    order_key: str,
    supplier_name: str | None,
    supplier_code: str | None,
    status: str,
    total_amount: float | int | None = None,
) -> list[dict[str, Any]]:
    explicit_sources = _supplier_queue_records(purchase_order)
    sources = explicit_sources or [
        {
            **purchase_order,
            "supplierName": supplier_name,
            "supplierCode": supplier_code,
        }
    ]
    assignments: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, source in enumerate(sources):
        source = {
            **({"totalAmount": total_amount, "finalConfirmedPrice": total_amount} if total_amount is not None else {}),
            **source,
        }
        assignment = erp_supplier_assignment_payload(
            source,
            order_key=order_key,
            purchase_order_id=f"erp:{order_key}",
            fallback_status=status,
            fallback_priority=index + 1,
        )
        if assignment is None:
            continue
        key = str(assignment.get("supplierId") or assignment.get("supplierCode") or assignment.get("supplierName"))
        if key in seen:
            continue
        seen.add(key)
        assignments.append(assignment)
    return assignments


def erp_purchase_order_has_supplier(purchase_order: dict[str, Any]) -> bool:
    return bool(
        _field(
            purchase_order,
            "partnerName",
            "partner_name",
            "supplierName",
            "supplier_name",
            "partnerCode",
            "partner_code",
            "supplierCode",
            "supplier_code",
        )
    )


def erp_purchase_order_status(purchase_order: dict[str, Any]) -> str:
    stage = (_str_or_none(_field(purchase_order, "currentStageCode", "current_stage_code")) or "").strip().lower()
    supplier_confirm_status = _str_or_none(
        _field(purchase_order, "supplierConfirmStatus", "supplier_confirm_status")
    )
    normalized_confirm_status = (supplier_confirm_status or "").strip().lower()
    if normalized_confirm_status in {"0", "pending", "pending_acceptance", "awaiting_supplier_acceptance", "待接单"}:
        return "pending_acceptance"
    if normalized_confirm_status in {"1", "accepted", "order_accepted", "supplier_order_accepted", "已接单"}:
        return "accepted"
    if normalized_confirm_status in {"rejected", "order_rejected", "supplier_rejected", "已拒单", "拒单", "已拒绝"}:
        return "rejected"
    status = _str_or_none(_field(purchase_order, "status", "orderStatus", "order_status"))
    if status == "4":
        return "cancelled"
    if status == "3" or stage == "finish_inbound":
        return "completed"
    if stage in {"shipping_logistics", "receiving_inspection"}:
        return "shipping"
    if stage == "follow_up":
        return "accepted"
    if status == "2" or stage in {"shipping_logistics", "receiving_inspection"}:
        return "accepted"
    return status or "awaiting_supplier_acceptance"


def erp_supplier_assignment_payload(
    source: dict[str, Any],
    *,
    order_key: str,
    purchase_order_id: str,
    fallback_status: str,
    fallback_priority: int,
) -> dict[str, Any] | None:
    partner_id = _int_or_none(_field(source, "partnerId", "partner_id", "supplierId", "supplier_id"))
    supplier_code = _str_or_none(
        _field(source, "partnerCode", "partner_code", "supplierCode", "supplier_code", "code")
    )
    supplier_name = _str_or_none(
        _field(source, "partnerName", "partner_name", "supplierName", "supplier_name", "name")
    )
    if partner_id is None and not supplier_code and not supplier_name:
        return None
    supplier_key = partner_id or supplier_code or supplier_name or "supplier"
    dispatch_id = _int_or_none(
        _field(
            source,
            "dispatchId",
            "dispatch_id",
            "erpDispatchId",
            "erp_dispatch_id",
            "supplierDispatchId",
            "supplier_dispatch_id",
            "acceptDispatchId",
            "accept_dispatch_id",
            "orderSupplierId",
            "order_supplier_id",
        )
    )
    deadline_at = _str_or_none(
        _field(
            source,
            "deadlineAt",
            "deadline_at",
            "acceptDeadlineAt",
            "accept_deadline_at",
            "acceptanceDeadlineAt",
            "acceptance_deadline_at",
            "replyDeadlineAt",
            "reply_deadline_at",
            "replyDeadline",
            "reply_deadline",
            "expectedDate",
            "expected_date",
            "deliveryDate",
            "delivery_date",
            "supplierPromisedDeliveryDate",
            "supplier_promised_delivery_date",
        )
    )
    submitted_at = _str_or_none(
        _field(source, "submittedAt", "submitted_at", "dispatchAt", "dispatch_at", "sentAt", "sent_at")
    )
    closed_at = _str_or_none(
        _field(
            source,
            "closedAt",
            "closed_at",
            "acceptedAt",
            "accepted_at",
            "supplierAcceptedAt",
            "supplier_accepted_at",
            "confirmTime",
            "confirm_time",
        )
    )
    priority_index = _int_or_none(_field(source, "priorityIndex", "priority_index", "rank", "rankNo", "rank_no"))
    total_amount = purchase_order_total_amount(source, [])
    payload = {
        "partnerId": partner_id,
        "supplierName": supplier_name,
        "supplierCode": supplier_code,
    }
    if total_amount is not None:
        payload["totalAmount"] = total_amount
        payload["totalPrice"] = total_amount
        payload["finalConfirmedPrice"] = total_amount
    if dispatch_id is not None:
        payload["dispatchId"] = dispatch_id
        payload["erpDispatchId"] = dispatch_id
    if deadline_at:
        payload["deadlineAt"] = deadline_at
    if submitted_at:
        payload["submittedAt"] = submitted_at
    if closed_at:
        payload["closedAt"] = closed_at
    return {
        "id": f"erp:{order_key}:supplier:{supplier_key}",
        "purchaseOrderId": purchase_order_id,
        "supplierId": str(supplier_key),
        "supplierCode": supplier_code or str(partner_id or supplier_name),
        "supplierName": supplier_name or supplier_code or str(partner_id),
        "priorityIndex": priority_index or fallback_priority,
        "status": erp_supplier_assignment_status(source, fallback=fallback_status),
        "partnerId": partner_id,
        "deadlineAt": deadline_at,
        "submittedAt": submitted_at,
        "closedAt": closed_at,
        "payload": payload,
    }


def erp_supplier_assignment_status(source: dict[str, Any], *, fallback: str) -> str:
    status = _str_or_none(
        _field(
            source,
            "supplierConfirmStatus",
            "supplier_confirm_status",
            "acceptanceStatus",
            "acceptance_status",
            "status",
        )
    )
    normalized = (status or "").strip().lower()
    if normalized in {"1", "accepted", "order_accepted", "supplier_order_accepted", "已接单"}:
        return "accepted"
    if normalized in {"rejected", "order_rejected", "supplier_rejected", "已拒单", "拒单", "已拒绝"}:
        return "rejected"
    if normalized in {"delivery_created", "supplier_delivery_created", "shipment_created"}:
        return "delivery_created"
    if normalized in {"shipping", "delivering", "arrival_pending", "发货中"}:
        return "shipping"
    if normalized in {
        "awaiting_supplier_acceptance",
        "accept_pending",
        "pending_acceptance",
        "pending",
        "0",
        "published",
        "待接单",
        "待供应商接单",
    }:
        return "pending_acceptance"
    return fallback or "pending_acceptance"


def _supplier_queue_records(record: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_dicts(
        record.get("supplierQueue")
        or record.get("supplier_queue")
        or record.get("acceptanceQueue")
        or record.get("acceptance_queue")
        or record.get("supplierAssignments")
        or record.get("supplier_assignments")
        or record.get("assignments")
        or record.get("candidateSuppliers")
        or record.get("candidate_suppliers")
        or record.get("suppliers")
        or record.get("candidates")
    )


def purchase_order_total_quantity(purchase_order: dict[str, Any], details: list[dict[str, Any]]) -> float | int | None:
    direct = _float_or_none(_field(purchase_order, "orderedQuantity", "ordered_quantity", "totalQuantity", "total_quantity"))
    if direct is not None:
        return direct
    total = sum(_float_or_none(_field(row, "quantity", "qty", "orderQuantity", "order_quantity")) or 0 for row in details)
    return total or None


def purchase_order_total_amount(purchase_order: dict[str, Any], details: list[dict[str, Any]]) -> float | int | None:
    direct = purchase_order_direct_total_amount(purchase_order)
    if direct is not None and direct > 0:
        return direct
    total = sum(
        _float_or_none(
            _field(row, "totalPrice", "total_price", "lineAmount", "line_amount", "amount")
        )
        or 0
        for row in details
    )
    if total > 0:
        return round(total, 2)
    return direct if direct is not None else None


def purchase_order_direct_total_amount(purchase_order: dict[str, Any]) -> float | int | None:
    return _float_or_none(
        _field(
            purchase_order,
            "finalConfirmedPrice",
            "final_confirmed_price",
            "totalPrice",
            "total_price",
            "totalAmount",
            "total_amount",
            "orderAmount",
            "order_amount",
            "amount",
        )
    )


def purchase_order_delivery_quantity(purchase_order: dict[str, Any], details: list[dict[str, Any]]) -> float | int | None:
    direct = _float_or_none(
        _field(
            purchase_order,
            "deliveryQuantity",
            "delivery_quantity",
            "supplierDeliveryQuantity",
            "supplier_delivery_quantity",
        )
    )
    if direct is not None:
        return direct
    total = sum(
        _float_or_none(
            _field(
                row,
                "deliveryQuantity",
                "delivery_quantity",
                "supplierDeliveryQuantity",
                "supplier_delivery_quantity",
            )
        )
        or 0
        for row in details
    )
    return total or None


def erp_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = erp_page_rows(payload)
    if rows:
        return rows
    data = payload.get("data")
    if isinstance(data, list):
        return _list_dicts(data)
    data_dict = _dict(data)
    return _list_dicts(
        data_dict.get("rows")
        or data_dict.get("items")
        or data_dict.get("records")
        or payload.get("details")
        or payload.get("detailList")
    )


def erp_data_object(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data")
    if isinstance(data, dict):
        return dict(data)
    return _dict(payload)


async def _erp_call(method: Any, *args: Any, **kwargs: Any) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(method, *args, **kwargs)
    except (ProcurementApiError, ValueError, httpx.HTTPError) as exc:
        raise ErpAuthorityLookupFailed(str(exc)) from exc


def _field(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in record and record.get(key) not in (None, ""):
            return record.get(key)
    return None


def _purchase_order_identity(purchase_order: dict[str, Any]) -> str | None:
    value = _field(purchase_order, "id", "orderId", "order_id", "orderNo", "order_no")
    text = _str_or_none(value)
    return text.upper() if text else None


def _identity_key(value: Any) -> str | None:
    text = _str_or_none(value)
    if not text:
        return None
    try:
        return str(int(text))
    except ValueError:
        return text.strip().upper()


def _purchase_order_identity_keys(record: dict[str, Any]) -> set[str]:
    values = [
        _field(record, "orderId", "order_id", "purchaseOrderId", "purchase_order_id"),
        _field(record, "orderNo", "order_no", "purchaseOrderNo", "purchase_order_no"),
    ]
    return {key for value in values for key in [_identity_key(value)] if key}


def _payload_order_identity_keys(order_payload: dict[str, Any]) -> set[str]:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
    keys = _purchase_order_identity_keys(order_payload)
    keys.update(_purchase_order_identity_keys(payload))
    keys.update(_purchase_order_identity_keys(erp_payload))
    for value in [
        order_payload.get("externalOrderId"),
        payload.get("id"),
        payload.get("orderId"),
        payload.get("order_id"),
        erp_payload.get("id"),
        erp_payload.get("orderId"),
        erp_payload.get("order_id"),
    ]:
        key = _identity_key(value)
        if key:
            keys.add(key)
    return keys


def design_order_keywords(order_payload: dict[str, Any]) -> list[str]:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
    values = [
        order_payload.get("requestNo"),
        payload.get("requestNo"),
        erp_payload.get("requestNo"),
        order_payload.get("orderNo"),
        payload.get("orderNo"),
        erp_payload.get("orderNo"),
        order_payload.get("requestKey"),
    ]
    keywords: list[str] = []
    for value in values:
        text = _str_or_none(value)
        if not text:
            continue
        pr_match = re.search(r"PR[A-Za-z0-9_.-]+", text, flags=re.I)
        if text.upper().startswith("PO") and pr_match is None:
            continue
        candidate = pr_match.group(0) if pr_match else text
        if candidate not in keywords:
            keywords.append(candidate)
    return keywords
