"""采购员确认拆单时的 ERP 权威拆单调用。"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.buyer_split_payloads import (
    _decision_row_request_id,
    _decision_rows_from_payload,
    _erp_split_assignments,
    _erp_split_summary,
    _existing_erp_group_from_decision,
    _fallback_requested_split_groups,
    _matching_decision_rows_for_task,
    _matching_fallback_group,
)
from backend.app.workflow.procurement.client import ProcurementApiError


async def confirm_erp_split(
    *,
    erp_client_factory: Callable[[str, str, float], Any],
    split_timeout_seconds: float,
    task: dict[str, Any],
    groups: list[dict[str, Any]],
    erp_token: str | None,
    settings: Settings,
) -> dict[str, Any]:
    token = str(erp_token or "").strip()
    if not token:
        raise ValueError("缺少 ERP 登录 token，不能生成真实拆单。请重新登录后再发布询价。")
    base_url = str(settings.procurement_base_url or "").strip()
    if not base_url:
        raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能生成真实拆单。")
    request_id = task_request_id(task)
    if request_id is None:
        raise ValueError("当前采购任务缺少 ERP requestId，不能提交真实拆单。")

    client = erp_client_factory(base_url, token, split_timeout_seconds)
    split_detail: dict[str, Any] | None = None
    assignments: list[dict[str, Any]] = []
    confirm_payload: dict[str, Any] = {
        "requestId": request_id,
        "assignments": assignments,
        "autoRoute": False,
    }
    try:
        split_detail = await asyncio.to_thread(client.get_split_detail, request_id)
        assignments = _erp_split_assignments(split_detail, groups)
        # Agent 负责编排拆单后的协作流程，ERP 负责真实拆单落库和状态校验。
        confirm_payload = {
            "requestId": request_id,
            "assignments": assignments,
            "autoRoute": False,
        }
        split_result = await asyncio.to_thread(client.confirm_split, confirm_payload)
    except ProcurementApiError as exc:
        if is_no_split_detail_error(exc.message):
            recovered_split = await recover_existing_erp_split(
                client=client,
                task=task,
                request_id=request_id,
                requested_groups=groups,
                assignments=assignments,
                reason=exc.message,
            )
            if recovered_split is not None:
                return recovered_split
        raise ValueError(f"ERP 拆单提交失败：{exc.message}") from exc
    except Exception as exc:
        raise ValueError(f"ERP 拆单提交失败：{exc}") from exc

    if split_detail is None:
        raise ValueError("ERP 拆单提交失败：未返回拆单明细。")
    return {
        "requestId": request_id,
        "detail": split_detail,
        "payload": confirm_payload,
        "result": split_result,
        "summary": _erp_split_summary(
            request_id=request_id,
            assignments=assignments,
            split_result=split_result,
        ),
    }


async def recover_existing_erp_split(
    *,
    client: Any,
    task: dict[str, Any],
    request_id: int,
    requested_groups: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
    reason: str,
) -> dict[str, Any] | None:
    try:
        decision_payload = await asyncio.to_thread(client.list_decisions)
    except Exception:
        return None

    decision_rows = _decision_rows_from_payload(decision_payload)
    request_rows = [row for row in decision_rows if _decision_row_request_id(row) == request_id]
    recovered_request_id = request_id
    if not request_rows:
        request_rows = _matching_decision_rows_for_task(decision_rows, task)
        recovered_request_id = (
            _decision_row_request_id(request_rows[0]) if request_rows else request_id
        ) or request_id
    if not request_rows:
        return None

    erp_groups: list[dict[str, Any]] = []
    result_groups: list[dict[str, Any]] = []
    fallback_groups = _fallback_requested_split_groups(task, requested_groups)
    for index, row in enumerate(request_rows, start=1):
        group_id = _int_or_none(
            _first_non_empty(row, "groupId", "group_id", "splitGroupId", "split_group_id", "id")
        )
        if group_id is None:
            continue
        group_no = _str_or_none(_first_non_empty(row, "groupNo", "group_no"))
        fallback_group = _matching_fallback_group(row, fallback_groups, index)
        try:
            detail_payload = await asyncio.to_thread(client.get_decision, group_id)
        except Exception:
            detail_payload = {}
        group = _existing_erp_group_from_decision(
            row=row,
            detail_payload=_dict(detail_payload),
            requested_group=fallback_group,
            index=index,
        )
        if not _list_dicts(group.get("details")):
            continue
        erp_groups.append(group)
        result_groups.append({"groupId": group_id, "groupNo": group_no})

    if not erp_groups:
        return None

    split_detail = {
        "requestId": recovered_request_id,
        "originalRequestId": request_id if recovered_request_id != request_id else None,
        "pendingDetails": [
            detail for group in erp_groups for detail in _list_dicts(group.get("details"))
        ],
        "groups": erp_groups,
        "alreadyConfirmed": True,
        "recoverReason": reason,
    }
    split_result = {
        "requestId": recovered_request_id,
        "originalRequestId": request_id if recovered_request_id != request_id else None,
        "groupCount": len(result_groups),
        "groups": result_groups,
        "alreadyConfirmed": True,
        "recoverReason": reason,
    }
    return {
        "requestId": recovered_request_id,
        "detail": split_detail,
        "payload": {
            "requestId": recovered_request_id,
            "assignments": assignments,
            "autoRoute": False,
        },
        "result": split_result,
        "summary": _erp_split_summary(
            request_id=recovered_request_id,
            assignments=assignments,
            split_result=split_result,
        ),
    }


def task_request_id(task: dict[str, Any]) -> int | None:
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


def is_no_split_detail_error(message: str | None) -> bool:
    text = str(message or "")
    return any(
        keyword in text
        for keyword in (
            "没有可拆单明细",
            "无可拆单明细",
            "不存在可拆单明细",
            "未返回可拆单明细",
        )
    )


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
