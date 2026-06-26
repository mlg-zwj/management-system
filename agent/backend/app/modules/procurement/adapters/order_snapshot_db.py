"""ERP DB fallback snapshots for purchase workbench orders."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import asyncpg

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.order_payload_utils import (
    _int_or_none,
    _str_or_none,
)

ACTIVE_SPLIT_GROUP_SQL = """
SELECT
  g.id::text AS group_id,
  g.group_no,
  g.request_id::text AS request_id,
  g.request_no,
  g.group_status,
  g.split_status,
  g.current_stage_code,
  g.group_name,
  g.biz_type,
  g.category_name,
  g.detail_count,
  g.total_quantity,
  g.receive_site_id,
  g.receive_site_name,
  g.receive_site_type,
  g.receive_address_snapshot,
  g.mold_no,
  pr.expected_date,
  pr.status AS request_status
FROM purchase_request_split_group g
JOIN purchase_request pr ON pr.id = g.request_id
WHERE coalesce(g.is_deleted, 0) = 0
  AND coalesce(pr.is_deleted, 0) = 0
  AND coalesce(pr.status, 0) IN (1, 2)
  AND lower(trim(coalesce(g.group_status, ''))) NOT IN (
    'ordered', 'order_created', 'cancelled', 'canceled', 'deleted', 'rejected'
  )
ORDER BY g.request_id, g.id
"""

GROUP_DETAILS_SQL = """
SELECT
  g.id::text AS group_id,
  d.id::text AS group_detail_id,
  d.request_detail_id::text AS request_detail_id,
  d.group_quantity AS quantity,
  d.sorted_no,
  d.material_no,
  d.material_name,
  d.specification,
  d.part_name,
  d.material_mark,
  rd.mold_no,
  rd.remark AS detail_remark
FROM purchase_request_split_group_detail d
JOIN purchase_request_split_group g ON g.id = d.group_id
LEFT JOIN purchase_request_detail rd ON rd.id = d.request_detail_id
WHERE g.id = ANY($1::bigint[])
ORDER BY g.id, d.sorted_no NULLS LAST, d.id
"""

GROUP_DISPATCH_SQL = """
SELECT
  source_id::text AS group_id,
  id::text AS dispatch_id,
  supplier_id::text AS supplier_id,
  supplier_code,
  supplier_name,
  status,
  priority_index,
  deadline_at,
  published_at,
  closed_at,
  closed_reason
FROM purchase_supplier_ai_dispatch
WHERE source_type = 'split_group'
  AND source_id = ANY($1::bigint[])
  AND coalesce(is_deleted, 0) = 0
ORDER BY source_id, priority_index NULLS LAST, id
"""

GROUP_CANDIDATE_SQL = """
SELECT
  split_group_id::text AS group_id,
  partner_id::text AS supplier_id,
  partner_name AS supplier_name,
  rank_no AS priority_index,
  status,
  source_type
FROM purchase_request_group_supplier_candidate
WHERE split_group_id = ANY($1::bigint[])
ORDER BY split_group_id, rank_no NULLS LAST, id
"""


async def active_purchase_workbench_payloads(settings: Settings) -> list[dict[str, Any]]:
    if not str(settings.erp_db_host or "").strip():
        return []
    conn: asyncpg.Connection | None = None
    try:
        conn = await asyncpg.connect(
            host=settings.erp_db_host,
            port=settings.erp_db_port,
            user=settings.erp_db_username,
            password=settings.erp_db_password,
            database=settings.erp_db_database,
            timeout=5.0,
        )
        group_rows = [dict(row) for row in await conn.fetch(ACTIVE_SPLIT_GROUP_SQL)]
        group_ids = [
            group_id
            for group in group_rows
            if (group_id := _int_or_none(group.get("group_id"))) is not None
        ]
        if not group_ids:
            return []
        detail_rows = [dict(row) for row in await conn.fetch(GROUP_DETAILS_SQL, group_ids)]
        dispatch_rows = [dict(row) for row in await conn.fetch(GROUP_DISPATCH_SQL, group_ids)]
        candidate_rows = [dict(row) for row in await conn.fetch(GROUP_CANDIDATE_SQL, group_ids)]
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return []
    finally:
        if conn is not None:
            await conn.close()
    return _workbench_payloads(group_rows, detail_rows, dispatch_rows, candidate_rows)


def merge_workbench_payloads(
    primary: list[dict[str, Any]],
    fallback: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not fallback:
        return primary
    fallback_request_level_nos = {
        request_no
        for item in fallback
        if _is_request_level_payload(item)
        if (request_no := _str_or_none(item.get("requestNo")))
    }
    fallback_group_level_request_nos = {
        request_no
        for item in fallback
        if _is_group_level_payload(item)
        if (request_no := _str_or_none(item.get("requestNo")))
    }
    fallback_group_level_keys = {
        key for item in fallback if (key := _group_level_identity_key(item))
    }
    merged = [
        item
        for item in primary
        if not _is_group_level_duplicate(item, fallback_request_level_nos)
        and not _is_request_level_duplicate(item, fallback_group_level_request_nos)
        and not _is_matching_group_level_duplicate(item, fallback_group_level_keys)
    ]
    existing_keys = {_payload_identity_key(item) for item in merged}
    for item in fallback:
        key = _payload_identity_key(item)
        if key not in existing_keys:
            merged.append(item)
            existing_keys.add(key)
    return merged


def _is_request_level_payload(payload: dict[str, Any]) -> bool:
    request_no = _str_or_none(payload.get("requestNo"))
    order_no = _str_or_none(payload.get("orderNo"))
    return bool(request_no and (not order_no or order_no == request_no))


def _is_group_level_payload(payload: dict[str, Any]) -> bool:
    request_no = _str_or_none(payload.get("requestNo"))
    order_no = _str_or_none(payload.get("orderNo"))
    return bool(request_no and order_no and order_no != request_no and order_no.upper().startswith("PG"))


def _is_group_level_duplicate(payload: dict[str, Any], request_nos: set[str]) -> bool:
    request_no = _str_or_none(payload.get("requestNo"))
    order_no = _str_or_none(payload.get("orderNo"))
    if not request_no or request_no not in request_nos or not order_no:
        return False
    if order_no == request_no:
        return False
    return order_no.upper().startswith("PG")


def _is_request_level_duplicate(payload: dict[str, Any], request_nos: set[str]) -> bool:
    request_no = _str_or_none(payload.get("requestNo"))
    order_no = _str_or_none(payload.get("orderNo"))
    return bool(request_no and request_no in request_nos and (not order_no or order_no == request_no))


def _is_matching_group_level_duplicate(payload: dict[str, Any], group_keys: set[str]) -> bool:
    key = _group_level_identity_key(payload)
    return bool(key and key in group_keys)


def _group_level_identity_key(payload: dict[str, Any]) -> str | None:
    if not _is_group_level_payload(payload):
        return None
    request_no = _str_or_none(payload.get("requestNo"))
    order_no = _str_or_none(payload.get("orderNo"))
    if not request_no or not order_no:
        return None
    return f"{request_no.upper()}:{order_no.upper()}"


def _workbench_payloads(
    groups: list[dict[str, Any]],
    details: list[dict[str, Any]],
    dispatches: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    details_by_group = _rows_by_key(details, "group_id")
    dispatches_by_group = _rows_by_key(dispatches, "group_id")
    candidates_by_group = _rows_by_key(candidates, "group_id")
    groups_by_request: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for group in groups:
        request_key = _str_or_none(group.get("request_id") or group.get("request_no"))
        if request_key:
            groups_by_request[request_key].append(group)

    payloads: list[dict[str, Any]] = []
    for request_key, request_groups in groups_by_request.items():
        if _request_should_emit_group_payloads(request_groups, dispatches_by_group):
            payloads.extend(
                _group_workbench_payload(
                    group,
                    details_by_group.get(_str_or_none(group.get("group_id")) or "", []),
                    dispatches_by_group.get(_str_or_none(group.get("group_id")) or "", []),
                    candidates_by_group.get(_str_or_none(group.get("group_id")) or "", []),
                )
                for group in request_groups
            )
            continue
        payloads.append(
            _request_workbench_payload(
                request_key,
                request_groups,
                details_by_group,
                candidates_by_group,
            )
        )
    return payloads


def _request_should_emit_group_payloads(
    request_groups: list[dict[str, Any]],
    dispatches_by_group: dict[str, list[dict[str, Any]]],
) -> bool:
    return any(
        dispatches_by_group.get(_str_or_none(group.get("group_id")) or "")
        or _group_is_after_split_stage(group)
        for group in request_groups
    )


def _group_is_after_split_stage(group: dict[str, Any]) -> bool:
    advanced_values = {
        "supplier_decision",
        "pending_pricing_confirm",
        "pricing_confirm",
        "pending_decision",
        "decision_pending",
        "quote_collecting",
        "quote_pending",
        "inquiry_sent",
        "quoted",
        "quote_collected",
        "manual_review",
        "direct_award",
    }
    for key in ("group_status", "split_status", "current_stage_code"):
        value = (_str_or_none(group.get(key)) or "").strip().lower()
        if value in advanced_values:
            return True
    return False


def _request_workbench_payload(
    request_key: str,
    request_groups: list[dict[str, Any]],
    details_by_group: dict[str, list[dict[str, Any]]],
    candidates_by_group: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    split_groups = [
        _split_group_payload(
            group,
            details_by_group.get(_str_or_none(group.get("group_id")) or "", []),
            candidates_by_group.get(_str_or_none(group.get("group_id")) or "", []),
        )
        for group in request_groups
    ]
    all_details = [
        detail
        for group in split_groups
        for detail in group.get("details", [])
        if isinstance(detail, dict)
    ]
    first_group = request_groups[0]
    request_no = _str_or_none(first_group.get("request_no")) or request_key
    request_id = _str_or_none(first_group.get("request_id")) or request_key
    payload = {
        "requestId": request_id,
        "requestNo": request_no,
        "orderNo": request_no,
        "moldNo": _str_or_none(first_group.get("mold_no")),
        "details": all_details,
        "pendingDetails": all_details,
        "splitGroups": split_groups,
        "detailCount": len(all_details),
        "itemCount": len(all_details),
        "totalQuantity": sum(_number(detail.get("quantity")) for detail in all_details) or None,
        "erpPayload": {
            "requestId": request_id,
            "requestNo": request_no,
            "groups": request_groups,
            "source": "erp_db_workbench",
        },
        "erpEvidence": "erp_db_workbench",
    }
    return {
        "id": f"erp:workbench:{request_id}",
        "requestKey": f"erp:{request_id or request_no}",
        "externalOrderId": request_id,
        "orderNo": request_no,
        "requestNo": request_no,
        "orderType": "erp_purchase_request",
        "priceStatus": "pending_split",
        "businessStage": "split",
        "status": "pending_split",
        "payload": payload,
        "erpProgress": {
            "requestId": request_id,
            "requestNo": request_no,
            "source": "erp_db_workbench",
        },
        "assignments": [],
        "createdAt": _str_or_none(first_group.get("expected_date")),
    }


def _group_workbench_payload(
    group: dict[str, Any],
    details: list[dict[str, Any]],
    dispatches: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    split_group = _split_group_payload(group, details, candidates)
    group_details = [
        detail for detail in split_group.get("details", []) if isinstance(detail, dict)
    ]
    assignments = [_assignment_payload(row) for row in dispatches]
    assignments = [item for item in assignments if item is not None]
    request_id = _str_or_none(group.get("request_id"))
    request_no = _str_or_none(group.get("request_no")) or request_id
    group_id = _str_or_none(group.get("group_id"))
    group_no = _str_or_none(group.get("group_no")) or f"PG-{group_id or request_no}"
    status, business_stage, price_status = _group_workbench_status(group, bool(assignments))
    candidate_suppliers = split_group.get("candidateSuppliers") or []
    payload = {
        "requestId": request_id,
        "requestNo": request_no,
        "orderNo": group_no,
        "groupId": group_id,
        "group_id": group_id,
        "groupNo": group_no,
        "group_no": group_no,
        "moldNo": _str_or_none(group.get("mold_no")),
        "details": group_details,
        "pendingDetails": group_details,
        "splitGroups": [split_group],
        "candidateSuppliers": candidate_suppliers,
        "detailCount": len(group_details),
        "itemCount": len(group_details),
        "totalQuantity": sum(_number(detail.get("quantity")) for detail in group_details)
        or group.get("total_quantity"),
        "erpPayload": {
            "requestId": request_id,
            "requestNo": request_no,
            "group": group,
            "groups": [group],
            "source": "erp_db_workbench",
        },
        "erpEvidence": "split_group",
    }
    return {
        "id": f"erp:workbench:group:{group_id or group_no}",
        "requestKey": f"erp:split-group:{group_id or group_no}",
        "externalOrderId": group_id,
        "orderNo": group_no,
        "requestNo": request_no,
        "orderType": "erp_decision_group",
        "priceStatus": price_status,
        "businessStage": business_stage,
        "status": status,
        "payload": payload,
        "erpProgress": {
            **group,
            "requestId": request_id,
            "requestNo": request_no,
            "groupId": group_id,
            "groupNo": group_no,
            "source": "erp_db_workbench",
        },
        "assignments": assignments,
        "createdAt": _str_or_none(group.get("expected_date")),
    }


def _group_workbench_status(
    group: dict[str, Any],
    has_dispatch: bool,
) -> tuple[str, str, str]:
    if has_dispatch:
        return "quote_collecting", "quote", "requires_quote"
    if _group_is_after_split_stage(group):
        return "pending_decision", "decision", "pending_decision"
    return "pending_split", "split", "pending_split"


def _split_group_payload(
    group: dict[str, Any],
    details: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    group_id = _str_or_none(group.get("group_id"))
    group_no = _str_or_none(group.get("group_no"))
    return {
        **group,
        "groupId": group_id,
        "group_id": group_id,
        "groupNo": group_no,
        "group_no": group_no,
        "details": [_detail_payload(item, group) for item in details],
        "detailIds": [
            value
            for detail in details
            if (value := _str_or_none(detail.get("request_detail_id"))) is not None
        ],
        "candidateSuppliers": [_candidate_payload(item) for item in candidates],
        "detailCount": _int_or_none(group.get("detail_count")) or len(details),
        "totalQuantity": group.get("total_quantity"),
    }


def _detail_payload(row: dict[str, Any], group: dict[str, Any]) -> dict[str, Any]:
    quantity = row.get("quantity")
    return {
        **row,
        "id": _str_or_none(row.get("request_detail_id") or row.get("group_detail_id")),
        "detailId": _str_or_none(row.get("request_detail_id") or row.get("group_detail_id")),
        "requestDetailId": _str_or_none(row.get("request_detail_id")),
        "materialNo": _str_or_none(row.get("material_no")),
        "materialName": _str_or_none(row.get("material_name")),
        "partName": _str_or_none(row.get("part_name")),
        "moldNo": _str_or_none(row.get("mold_no") or group.get("mold_no")),
        "quantity": quantity,
        "remainingQuantity": quantity,
        "groupNo": _str_or_none(group.get("group_no")),
    }


def _assignment_payload(row: dict[str, Any]) -> dict[str, Any] | None:
    supplier_id = _str_or_none(row.get("supplier_id"))
    supplier_name = _str_or_none(row.get("supplier_name"))
    supplier_code = _str_or_none(row.get("supplier_code"))
    if not supplier_id and not supplier_name and not supplier_code:
        return None
    group_id = _str_or_none(row.get("group_id")) or "group"
    dispatch_id = _str_or_none(row.get("dispatch_id"))
    supplier_key = supplier_id or supplier_code or supplier_name or "supplier"
    status = _assignment_status(row.get("status"))
    payload = {
        **row,
        "partnerId": supplier_id,
        "supplierId": supplier_id,
        "supplierName": supplier_name,
        "supplierCode": supplier_code,
        "dispatchId": dispatch_id,
        "erpDispatchId": dispatch_id,
    }
    return {
        "id": f"erp:decision:{group_id}:supplier:{supplier_key}",
        "purchaseOrderId": f"erp:decision:{group_id}",
        "supplierId": supplier_key,
        "supplierCode": supplier_code or supplier_id or supplier_name,
        "supplierName": supplier_name or supplier_code or supplier_id,
        "priorityIndex": _int_or_none(row.get("priority_index")),
        "status": status,
        "partnerId": _int_or_none(supplier_id),
        "deadlineAt": _str_or_none(row.get("deadline_at")),
        "submittedAt": _str_or_none(row.get("published_at")),
        "closedAt": _str_or_none(row.get("closed_at")),
        "payload": payload,
    }


def _candidate_payload(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "partnerId": _str_or_none(row.get("supplier_id")),
        "supplierId": _str_or_none(row.get("supplier_id")),
        "supplierName": _str_or_none(row.get("supplier_name")),
        "priorityIndex": _int_or_none(row.get("priority_index")),
        "status": _str_or_none(row.get("status")),
    }


def _assignment_status(value: Any) -> str:
    normalized = (_str_or_none(value) or "").strip().lower()
    if normalized in {"quote_pending", "pending_quote", "quote_collecting"}:
        return "quote_collecting"
    if normalized in {"pending", "published", "0"}:
        return "pending_acceptance"
    if normalized in {"closed", "cancelled", "canceled", "deleted"}:
        return "cancelled"
    return normalized or "quote_collecting"


def _rows_by_key(rows: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        value = _str_or_none(row.get(key))
        if value:
            grouped[value].append(row)
    return grouped


def _payload_identity_key(payload: dict[str, Any]) -> str:
    return (
        _str_or_none(payload.get("requestKey"))
        or _str_or_none(payload.get("id"))
        or _str_or_none(payload.get("orderNo"))
        or ""
    ).lower()


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0
