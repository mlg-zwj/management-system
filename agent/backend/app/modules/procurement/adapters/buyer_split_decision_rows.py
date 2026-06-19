"""采购员已拆单决策行恢复 payload 适配。"""

from __future__ import annotations

import re
from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _clean_none,
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _first_non_empty_from_sources,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import _group_details


def _decision_rows_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    source = _dict(payload)
    return _first_list_dicts(source, "rows", "items", "list", "groups", "data")


def _decision_row_request_id(row: dict[str, Any]) -> int | None:
    return _int_or_none(
        _first_non_empty(
            row,
            "requestId",
            "request_id",
            "purchaseRequestId",
            "purchase_request_id",
            "approvalRequestId",
            "approval_request_id",
        )
    )


def _task_request_id(task: dict[str, Any]) -> int | None:
    sources = [
        task,
        _dict(task.get("approvalResult")),
        _dict(task.get("purchaseApproval")),
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
    ]
    for source in sources:
        value = _first_non_empty(
            source,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
            "id",
        )
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    request_key = _str_or_none(task.get("requestKey"))
    if request_key:
        match = re.search(r"(?:purchase-approval|approval|request)[:\-](\d+)", request_key)
        if match:
            return _int_or_none(match.group(1))
    return None


def _fallback_requested_split_groups(
    task: dict[str, Any],
    requested_groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    source_groups = requested_groups or _list_dicts(task.get("splitGroups"))
    fallback_groups: list[dict[str, Any]] = []
    for group in source_groups:
        fallback_groups.append(
            {
                **group,
                "details": _group_details(group, task),
            }
        )
    return fallback_groups


def _matching_fallback_group(
    row: dict[str, Any],
    fallback_groups: list[dict[str, Any]],
    index: int,
) -> dict[str, Any]:
    row_group_key = _str_or_none(_first_non_empty(row, "groupKey", "group_key"))
    row_category = _str_or_none(_first_non_empty(row, "categoryName", "category_name"))
    row_biz_type = _str_or_none(_first_non_empty(row, "bizType", "biz_type"))
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    for group in fallback_groups:
        group_key = _str_or_none(_first_non_empty(group, "groupKey", "group_key"))
        if row_group_key and group_key == row_group_key:
            return group
    for group in fallback_groups:
        group_category = _str_or_none(_first_non_empty(group, "categoryName", "category_name"))
        group_biz_type = _str_or_none(_first_non_empty(group, "bizType", "biz_type"))
        group_mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no"))
        if row_category and group_category == row_category:
            return group
        if row_biz_type and group_biz_type == row_biz_type:
            return group
        if row_mold_no and group_mold_no == row_mold_no:
            return group
    return fallback_groups[index - 1] if index - 1 < len(fallback_groups) else {}


def _matching_decision_rows_for_task(
    decision_rows: list[dict[str, Any]],
    task: dict[str, Any],
) -> list[dict[str, Any]]:
    request_no = _str_or_none(_first_non_empty(task, "requestNo", "orderNo"))
    mold_nos = _task_mold_nos(task)
    matched = [
        row
        for row in decision_rows
        if _decision_row_matches_task(row, request_no=request_no, mold_nos=mold_nos)
    ]
    matched.sort(
        key=lambda row: (
            _decision_row_request_id(row) or 0,
            _int_or_none(_first_non_empty(row, "groupId", "group_id", "id")) or 0,
        )
    )
    return matched


def _decision_row_matches_task(
    row: dict[str, Any],
    *,
    request_no: str | None,
    mold_nos: set[str],
) -> bool:
    row_request_no = _str_or_none(_first_non_empty(row, "requestNo", "request_no"))
    if request_no and row_request_no == request_no:
        return True
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    return bool(row_mold_no and row_mold_no in mold_nos)


def _task_mold_nos(task: dict[str, Any]) -> set[str]:
    mold_nos: set[str] = set()
    for source in [
        task,
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
        _dict(task.get("approvalResult")),
    ]:
        mold_no = _str_or_none(_first_non_empty(source, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for detail in _list_dicts(task.get("details")):
        mold_no = _str_or_none(_first_non_empty(detail, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for group in _list_dicts(task.get("splitGroups")):
        mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
        for detail in _list_dicts(group.get("details")):
            detail_mold_no = _str_or_none(_first_non_empty(detail, "moldNo", "mold_no", "moldCode"))
            if detail_mold_no:
                mold_nos.add(detail_mold_no)
    return mold_nos


def _existing_erp_group_from_decision(
    *,
    row: dict[str, Any],
    detail_payload: dict[str, Any],
    requested_group: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    sources = [detail_payload, row, requested_group]
    group_id = _int_or_none(_first_non_empty_from_sources(sources, "groupId", "group_id", "id"))
    group_no = _str_or_none(_first_non_empty_from_sources(sources, "groupNo", "group_no"))
    group_key = (
        _str_or_none(
            _first_non_empty_from_sources(
                sources,
                "groupKey",
                "group_key",
                "erpGroupKey",
                "erp_group_key",
            )
        )
        or _str_or_none(requested_group.get("groupKey"))
        or f"erp-existing:{group_id or group_no or index}"
    )
    details = (
        _first_list_dicts(detail_payload, "details", "detailRows", "detail_rows", "rows", "items")
        or _first_list_dicts(row, "details", "detailRows", "detail_rows", "rows", "items")
        or _list_dicts(requested_group.get("details"))
    )
    detail_ids = [
        detail_id
        for detail in details
        if (
            detail_id := _int_or_none(
                _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
            )
        )
        is not None
    ]
    return _clean_none(
        {
            "groupKey": group_key,
            "groupId": group_id,
            "groupNo": group_no,
            "categoryName": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "categoryName",
                    "category_name",
                    "ruleCategory",
                    "rule_category",
                )
            ),
            "bizType": _str_or_none(
                _first_non_empty_from_sources(sources, "bizType", "biz_type", "materialCategory")
            ),
            "moldNo": _str_or_none(_first_non_empty_from_sources(sources, "moldNo", "mold_no")),
            "receiveSiteId": _int_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteId", "receive_site_id")
            ),
            "receiveSiteName": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteName", "receive_site_name")
            ),
            "receiveSiteType": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteType", "receive_site_type")
            ),
            "receiveAddressSnapshot": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "receiveAddressSnapshot",
                    "receive_address_snapshot",
                )
            ),
            "groupStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "groupStatus", "group_status")
            ),
            "splitStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "splitStatus", "split_status")
            ),
            "orderId": _first_non_empty_from_sources(sources, "orderId", "order_id"),
            "orderNo": _str_or_none(_first_non_empty_from_sources(sources, "orderNo", "order_no")),
            "detailIds": detail_ids,
            "details": details,
        }
    )
