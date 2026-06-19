"""Outsource exception list/report backed by ERP APIs."""

from __future__ import annotations

import re
from typing import Any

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
import httpx

LIST_KEYWORDS = (
    "查",
    "查看",
    "有哪些",
    "有没有",
    "列表",
    "记录",
    "历史",
)

REPORT_KEYWORDS = (
    "上报",
    "登记",
    "反馈",
    "报告",
)


def looks_like_outsource_exception_list(question: str) -> bool:
    normalized = question.strip()
    if any(keyword in normalized for keyword in REPORT_KEYWORDS):
        return False
    if any(keyword in normalized for keyword in LIST_KEYWORDS):
        return True
    return bool(re.search(r"(异常|问题).*(有哪些|多少|几条|查询|查看)", normalized))


def build_exception_list_request(*, question: str, query: str | None = None) -> dict[str, Any]:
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
        "intent": "list_exceptions",
        "scope": "current_user",
        "question": question.strip(),
        "filters": filters,
        "pageNum": 1,
        "pageSize": 10,
        "readOnly": True,
    }


def run_outsource_exception_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    confirm: bool = True,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """List or report outsource exceptions depending on the user wording."""

    if looks_like_outsource_exception_list(question):
        request = build_exception_list_request(question=question, query=query)
        result = _run_exception_query(
            base_url=base_url,
            token=token,
            request=request,
            timeout=timeout,
        )
        result["skillName"] = "outsource_exception"
        result["mode"] = "list"
        return result

    report_result = run_outsource_action_skill(
        base_url=base_url,
        token=token,
        skill_name="report_exception",
        question=question,
        payload=build_outsource_action_payload(
            action="report_exception",
            question=question,
            payload={"confirm": confirm, "description": question.strip()},
        ),
        timeout=timeout,
    )
    report_result["skillName"] = "outsource_exception"
    report_result["mode"] = "report"
    return report_result


def _run_exception_query(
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
            message="尚未配置 ERP 地址，无法查询委外异常。",
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message="缺少 ERP 登录 token，无法查询委外异常。",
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
