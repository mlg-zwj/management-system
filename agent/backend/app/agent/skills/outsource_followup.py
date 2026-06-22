"""Outsource followup (progress query + optional reminder) backed by ERP APIs."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.agent.skills.outsource_actions import (
    run_outsource_action_skill,
)
from backend.app.modules.outsource.adapters.action_payloads import (
    ORDER_NO_RE,
    PROJECT_NO_RE,
    build_outsource_action_payload,
)
from backend.app.agent.skills.outsource_query import (
    _error_result,
    _extract_mold_no,
    _extract_project_no,
    _normalize_response,
)
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

REMIND_KEYWORDS = (
    "催",
    "催一下",
    "催单",
    "催办",
    "提醒",
    "跟进一下",
    "跟一下",
)


def looks_like_outsource_remind_request(question: str) -> bool:
    normalized = question.strip()
    return any(keyword in normalized for keyword in REMIND_KEYWORDS)


def build_followup_query_request(*, question: str, query: str | None = None) -> dict[str, Any]:
    filters: dict[str, Any] = {}
    mold_no = _extract_mold_no(question) or _extract_mold_no(query or "")
    if mold_no:
        filters["moldNo"] = mold_no
    project_no = _extract_project_no(question) or _extract_project_no(query or "")
    order_no = _extract_order_no(question) or _extract_order_no(query or "")
    if project_no:
        filters["projectNo"] = project_no
    if order_no:
        filters["orderNo"] = order_no
    return {
        "intent": "followup_progress",
        "scope": "current_user",
        "question": question.strip(),
        "filters": filters,
        "pageNum": 1,
        "pageSize": 5,
        "readOnly": True,
    }


def run_outsource_followup_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    send_reminder: bool | None = None,
    confirm: bool = True,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query followup progress and optionally send a reminder to the processor."""

    should_remind = looks_like_outsource_remind_request(question) if send_reminder is None else bool(send_reminder)
    request = build_followup_query_request(question=question, query=query)
    progress_result = _run_followup_query(
        base_url=base_url,
        token=token,
        request=request,
        timeout=timeout,
    )
    progress_result["skillName"] = "outsource_followup"
    progress_result["intent"] = "followup_progress"
    progress_result["sendReminder"] = should_remind

    if not should_remind:
        return progress_result

    status = str(progress_result.get("status") or "ok")
    if status not in {"ok"}:
        progress_result["reminderStatus"] = "skipped"
        progress_result["reminderMessage"] = "进度查询未成功，已跳过催办发送。"
        return progress_result

    reminder_eligible = progress_result.get("reminderEligible")
    if reminder_eligible is False:
        progress_result["reminderStatus"] = "skipped"
        progress_result["reminderMessage"] = "当前没有可催办的进行中工单，已跳过催办发送。"
        return progress_result

    reminder_result = run_outsource_action_skill(
        base_url=base_url,
        token=token,
        skill_name="followup_remind",
        question=question,
        payload=build_outsource_action_payload(
            action="followup_remind",
            question=question,
            payload={"confirm": confirm},
        ),
        timeout=timeout,
    )
    progress_result["reminderResult"] = reminder_result
    progress_result["reminderStatus"] = str(reminder_result.get("status") or "")
    progress_result["reminderMessage"] = str(reminder_result.get("message") or "")
    return progress_result


def _run_followup_query(
    *,
    base_url: str | None,
    token: str | None,
    request: dict[str, Any],
    timeout: float,
) -> dict[str, Any]:
    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message="尚未配置 ERP 地址，无法查询委外进度。",
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message="缺少 ERP 登录 token，无法查询委外进度。",
        )
    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_outsource(request)
    except ProcurementApiError as exc:
        status = "erp_auth_error" if exc.status_code in {401, 403} else "erp_error"
        return _error_result(request, status=status, message=exc.message)
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接 ERP 委外查询接口失败：{exc}",
        )
    return _normalize_response(request, response)


def _extract_project_no(text: str) -> str | None:
    match = PROJECT_NO_RE.search(text)
    return match.group(0).upper() if match else None


def _extract_order_no(text: str) -> str | None:
    match = ORDER_NO_RE.search(text)
    return match.group(0) if match else None
