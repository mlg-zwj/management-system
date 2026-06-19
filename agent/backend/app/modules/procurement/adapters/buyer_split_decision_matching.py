"""采购员拆单决策行与任务匹配适配。"""

from __future__ import annotations

import re
from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)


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
