"""Read-only part status query skill backed by the ERP current-user API."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


def run_part_status_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    mold_no: str | None,
    part_no: str | None,
    project_no: str | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query ERP part status scoped to the current ERP user."""

    request = build_part_status_query_request(
        question=question,
        mold_no=mold_no,
        part_no=part_no,
        project_no=project_no,
    )
    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message=(
                "已识别为零件状态查询，但尚未配置 ERP 地址。请设置 PROCUREMENT_BASE_URL，"
                "并指向提供 /part-status/query 的 ERP 后端。"
            ),
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message="零件状态查询必须使用 ERP 当前登录 token，请重新登录 ERP 后再试。",
        )
    if not request["moldNo"] or not request["partNo"]:
        return _error_result(
            request,
            status="invalid_request",
            message="零件状态查询需要同时提供模具号和零件号。",
        )

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_part_status(
            mold_no=request["moldNo"],
            part_no=request["partNo"],
            project_no=request.get("projectNo") or None,
        )
    except ProcurementApiError as exc:
        status = "erp_error"
        message = exc.message
        if exc.status_code in {401, 403} or _is_auth_error(message):
            status = "erp_auth_error"
            message = "当前 ERP 登录已失效，或账号缺少零件状态查询权限。"
        elif exc.status_code == 404:
            message = "ERP 零件状态查询接口尚未启用：GET /part-status/query。"
        return _error_result(
            request,
            status=status,
            message=message,
            errors=[
                {
                    "step": "erp.part_status.query",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except ValueError as exc:
        return _error_result(
            request,
            status="invalid_request",
            message=str(exc),
            errors=[{"step": "erp.part_status.query", "error": str(exc)}],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接 ERP 零件状态查询接口失败：{exc}",
            errors=[{"step": "erp.part_status.query", "error": str(exc)}],
        )

    return _normalize_response(request, response)


def build_part_status_query_request(
    *,
    question: str,
    mold_no: str | None,
    part_no: str | None,
    project_no: str | None = None,
) -> dict[str, Any]:
    return {
        "intent": "part_status_query",
        "moldNo": str(mold_no or "").strip(),
        "partNo": str(part_no or "").strip(),
        "projectNo": str(project_no or "").strip(),
        "question": question.strip(),
        "readOnly": True,
    }


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data") if isinstance(response.get("data"), dict) else response
    data = data if isinstance(data, dict) else {}
    query = data.get("query") if isinstance(data.get("query"), dict) else {}
    part = data.get("part") if isinstance(data.get("part"), dict) else None
    current_status = data.get("currentStatus") if isinstance(data.get("currentStatus"), dict) else {}
    quantity_summary = (
        data.get("quantitySummary") if isinstance(data.get("quantitySummary"), dict) else {}
    )
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
    source_rows = data.get("sourceRows") if isinstance(data.get("sourceRows"), list) else []
    return {
        "status": str(data.get("status") or "ok"),
        "intent": "part_status_query",
        "request": request,
        "query": {
            "moldNo": str(query.get("moldNo") or request.get("moldNo") or ""),
            "partNo": str(query.get("partNo") or request.get("partNo") or ""),
            "projectNo": str(query.get("projectNo") or request.get("projectNo") or ""),
        },
        "part": part,
        "currentStatus": current_status,
        "quantitySummary": quantity_summary,
        "summary": summary,
        "sourceRows": [item for item in source_rows if isinstance(item, dict)],
        "phase": data.get("phase") if isinstance(data.get("phase"), dict) else {},
        "errors": [],
    }


def _error_result(
    request: dict[str, Any],
    *,
    status: str,
    message: str,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "intent": "part_status_query",
        "request": request,
        "query": {
            "moldNo": request.get("moldNo") or "",
            "partNo": request.get("partNo") or "",
            "projectNo": request.get("projectNo") or "",
        },
        "part": None,
        "currentStatus": {},
        "quantitySummary": {},
        "summary": {},
        "sourceRows": [],
        "phase": {},
        "message": message,
        "errors": errors or [],
    }


def _is_auth_error(message: str) -> bool:
    normalized = message.lower()
    return any(
        keyword in normalized
        for keyword in (
            "无权限",
            "权限",
            "token",
            "登录",
            "未授权",
            "unauthorized",
            "forbidden",
        )
    )
