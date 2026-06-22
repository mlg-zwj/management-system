"""Outsource project decision and inquiry actions backed by ERP APIs."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.modules.outsource.adapters import action_payloads
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

PROJECT_NO_RE = action_payloads.PROJECT_NO_RE
ORDER_NO_RE = action_payloads.ORDER_NO_RE
DECISION_KEYWORDS = action_payloads.DECISION_KEYWORDS
INQUIRY_KEYWORDS = action_payloads.INQUIRY_KEYWORDS
available_outsource_action_specs = action_payloads.available_outsource_action_specs
infer_outsource_actions = action_payloads.infer_outsource_actions
looks_like_outsource_write_action = action_payloads.looks_like_outsource_write_action
extract_project_no = action_payloads.extract_project_no
extract_supplier_ids = action_payloads.extract_supplier_ids
build_outsource_action_payload = action_payloads.build_outsource_action_payload


def run_outsource_action_skill(
    *,
    base_url: str | None,
    token: str | None,
    skill_name: str,
    question: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    if not (base_url or "").strip():
        return _error_result(
            skill_name,
            status="missing_config",
            message="尚未配置 ERP 地址，不能执行委外写操作。",
        )
    if not (token or "").strip():
        return _error_result(
            skill_name,
            status="missing_token",
            message="委外写操作必须使用 ERP 当前登录 token。",
        )

    request_payload = build_outsource_action_payload(
        action=skill_name,
        question=question,
        payload=payload,
    )
    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.run_outsource_action(request_payload)
    except ProcurementApiError as exc:
        status = "erp_auth_error" if exc.status_code in {401, 403} else "erp_error"
        return _error_result(
            skill_name,
            status=status,
            message=exc.message,
            request=request_payload,
            errors=[
                {
                    "step": "erp.outsource.action",
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            skill_name,
            status="connection_error",
            message=f"连接 ERP 委外动作接口失败：{exc}",
            request=request_payload,
        )

    return _normalize_action_response(skill_name, request_payload, response)


def run_outsource_action_sequence(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    actions: list[str],
    payload: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    if not actions:
        return _error_result(
            "",
            status="missing_action",
            message="没有识别到可执行的委外动作。",
        )

    results: list[dict[str, Any]] = []
    last_result: dict[str, Any] | None = None
    for index, action in enumerate(actions):
        last_result = run_outsource_action_skill(
            base_url=base_url,
            token=token,
            skill_name=action,
            question=question,
            payload=payload,
            timeout=timeout,
        )
        results.append(last_result)
        if str(last_result.get("status") or "") not in {"ok"}:
            break
        if action == "submit_decision" and "batch_inquiry" in actions[index + 1 :]:
            last_result["followUpHint"] = (
                "项目决策已提交，系统正在后台拆图和匹配加工商。"
                "请稍后再说「"
                f"{last_result.get('projectNo') or extract_project_no(question) or '该项目'}"
                " 询价加工商」发送询价。"
            )
            return {
                "skillName": "outsource_action_sequence",
                "status": "ok",
                "actions": actions[: index + 1],
                "results": results,
                "message": str(last_result.get("message") or "")
                + "\n"
                + str(last_result.get("followUpHint") or ""),
                "projectNo": last_result.get("projectNo") or extract_project_no(question),
            }

    assert last_result is not None
    if len(results) == 1:
        return last_result
    return {
        "skillName": "outsource_action_sequence",
        "status": "partial" if any(item.get("status") != "ok" for item in results) else "ok",
        "actions": actions,
        "results": results,
        "message": "\n".join(str(item.get("message") or "") for item in results if item.get("message")),
        "projectNo": extract_project_no(question),
    }


def _normalize_action_response(
    skill_name: str,
    request: dict[str, Any],
    response: dict[str, Any],
) -> dict[str, Any]:
    data = response
    if isinstance(response, dict) and isinstance(response.get("data"), dict):
        data = response["data"]
    if not isinstance(data, dict):
        data = {"raw": response}
    return {
        "skillName": skill_name,
        "status": data.get("status") or ("ok" if response else "erp_error"),
        "message": data.get("message") or "",
        "action": data.get("action") or skill_name,
        "projectNo": data.get("projectNo") or request.get("projectNo"),
        "projectId": data.get("projectId") or request.get("projectId"),
        "project": data.get("project"),
        "inquiry": data.get("inquiry"),
        "matchResult": data.get("matchResult"),
        "nextStep": data.get("nextStep"),
        "request": request,
        "response": data,
    }


def _error_result(
    skill_name: str,
    *,
    status: str,
    message: str,
    request: dict[str, Any] | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "skillName": skill_name,
        "status": status,
        "message": message,
        "request": request or {},
        "errors": errors or [],
    }
