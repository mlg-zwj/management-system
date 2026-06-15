"""Read-only warehouse inventory query skill backed by the ERP current-user API."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

WAREHOUSE_NAMES = ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"]
WAREHOUSE_ALIASES = {
    "材料库": "物料库",
    "原料库": "物料库",
    "物料库存": "物料库",
    "半成品库存": "半成品库",
    "成品库存": "成品库",
    "闲置库存": "闲置库",
    "临时库": "车间临时库",
    "车间临时库存": "车间临时库",
    "车间库": "车间临时库",
}


def run_warehouse_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    skill_name: str | None = None,
    intent: str | None = None,
    warehouse_name: str | None = None,
    mold_no: str | None = None,
    part_no: str | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query ERP warehouse inventory records scoped to the current ERP user."""

    request = build_warehouse_query_request(
        question=question,
        skill_name=skill_name,
        intent=intent,
        warehouse_name=warehouse_name,
        mold_no=mold_no,
        part_no=part_no,
    )
    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message=(
                "已识别为仓库库存查询，但尚未配置 ERP 地址。请设置 PROCUREMENT_BASE_URL，"
                "并指向提供 /api/ai/warehouse/query 的 ERP 后端。"
            ),
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message="仓库库存查询必须使用 ERP 当前登录 token，请重新登录 ERP 后再试。",
        )

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_warehouse_inventory(request)
    except ProcurementApiError as exc:
        status = "erp_error"
        message = exc.message
        if exc.status_code in {401, 403} or _is_auth_error(message):
            status = "erp_auth_error"
            message = "ERP 登录 token 已失效，或当前用户没有仓库库存 AI 查询权限。"
        elif exc.status_code == 404:
            message = "ERP 仓库库存 AI 查询接口尚未启用：POST /api/ai/warehouse/query。"
        return _error_result(
            request,
            status=status,
            message=message,
            errors=[
                {
                    "step": "erp.warehouse.query",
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
            errors=[{"step": "erp.warehouse.query", "error": str(exc)}],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接 ERP 仓库查询接口失败：{exc}",
            errors=[{"step": "erp.warehouse.query", "error": str(exc)}],
        )

    return _normalize_response(request, response)


def build_warehouse_query_request(
    *,
    question: str,
    skill_name: str | None = None,
    intent: str | None = None,
    warehouse_name: str | None = None,
    mold_no: str | None = None,
    part_no: str | None = None,
) -> dict[str, Any]:
    normalized_warehouse = normalize_warehouse_name(warehouse_name)
    normalized_intent = str(intent or "").strip()
    if normalized_intent not in {
        "list_warehouses",
        "list_molds",
        "list_parts",
        "find_mold_warehouses",
    }:
        if skill_name == "warehouse_mold_query":
            normalized_intent = "list_molds"
        elif skill_name == "warehouse_list":
            normalized_intent = "list_warehouses"
        else:
            normalized_intent = "list_parts"
    request = {
        "intent": normalized_intent,
        "warehouseName": normalized_warehouse,
        "moldNo": str(mold_no or "").strip(),
        "question": question.strip(),
        "readOnly": True,
    }
    normalized_part_no = str(part_no or "").strip()
    if normalized_part_no:
        request["partNo"] = normalized_part_no
    return request


def normalize_warehouse_name(value: str | None) -> str:
    name = str(value or "").strip()
    if name in WAREHOUSE_NAMES:
        return name
    return WAREHOUSE_ALIASES.get(name, name if name in WAREHOUSE_NAMES else "")


def warehouse_list_result(question: str) -> dict[str, Any]:
    rows = [{"warehouseName": name} for name in WAREHOUSE_NAMES]
    return {
        "status": "ok",
        "intent": "list_warehouses",
        "request": build_warehouse_query_request(
            question=question,
            intent="list_warehouses",
        ),
        "warehouseName": "",
        "moldNo": "",
        "partNo": "",
        "warehouses": WAREHOUSE_NAMES,
        "moldNos": [],
        "columns": [{"key": "warehouseName", "label": "仓库"}],
        "rows": rows,
        "total": len(rows),
        "errors": [],
    }


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data") if isinstance(response.get("data"), dict) else response
    rows = data.get("rows") if isinstance(data.get("rows"), list) else []
    columns = data.get("columns") if isinstance(data.get("columns"), list) else []
    mold_nos = data.get("moldNos") if isinstance(data.get("moldNos"), list) else []
    warehouses = data.get("warehouses") if isinstance(data.get("warehouses"), list) else []
    total = data.get("total")
    return {
        "status": str(data.get("status") or "ok"),
        "intent": str(data.get("intent") or request.get("intent") or ""),
        "request": request,
        "warehouseName": str(data.get("warehouseName") or request.get("warehouseName") or ""),
        "moldNo": str(data.get("moldNo") or request.get("moldNo") or ""),
        "partNo": str(data.get("partNo") or request.get("partNo") or ""),
        "warehouses": [
            item if isinstance(item, dict) else str(item)
            for item in warehouses
            if item not in (None, "")
        ],
        "moldNos": [str(item) for item in mold_nos if item not in (None, "")],
        "columns": [item for item in columns if isinstance(item, dict)],
        "rows": [item for item in rows if isinstance(item, dict)],
        "total": total if isinstance(total, int) else len(rows),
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
        "intent": request.get("intent"),
        "request": request,
        "warehouseName": request.get("warehouseName") or "",
        "moldNo": request.get("moldNo") or "",
        "partNo": request.get("partNo") or "",
        "warehouses": [],
        "moldNos": [],
        "columns": [],
        "rows": [],
        "total": 0,
        "message": message,
        "errors": errors or [],
    }


def _is_auth_error(message: str) -> bool:
    return any(
        keyword in message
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
