"""Read-only outsource query skill backed by the ERP current-user API."""

from __future__ import annotations

import re
from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

OUTSOURCE_ORDER_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:EO|WO|OUT)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROJECT_CODE_RE = re.compile(r"(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])", re.I)
MOLD_CODE_RE = re.compile(r"(?<![A-Za-z0-9_.-])M[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])", re.I)

SUPPORTED_INTENTS = {
    "list_orders",
    "order_detail",
    "list_batches",
    "batch_detail",
    "list_pending_projects",
    "list_match_suppliers",
    "list_mold_outsource",
}

QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "委外主管",
    "委外",
    "外协",
    "加工方",
    "加工商",
    "工单",
    "批次",
    "项目",
    "匹配",
    "供应商",
    "详情",
    "明细",
    "状态",
    "进度",
    "待处理",
    "待决策",
    "最近",
    "当前",
    "我的",
)


def run_outsource_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query ERP outsource records scoped to the current ERP user."""

    request = build_outsource_query_request(
        question=question,
        query=_normalize_query(query or ""),
        intent=intent,
        filters=filters,
    )
    if request.get("intent") in {"order_detail", "batch_detail"} and not _has_primary_filter(
        request.get("filters", {})
    ):
        return _error_result(
            request,
            status="missing_identifier",
            message="查询委外详情需要提供委外单号、批次号、项目号或模号。",
        )

    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message=(
                "已识别为委外查询，但尚未配置 ERP 地址。请设置 PROCUREMENT_BASE_URL，"
                "并指向提供 /api/ai/outsource/query 的 ERP 后端。"
            ),
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message="委外查询必须使用 ERP 当前登录 token，请重新登录 ERP 后再试。",
        )

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_outsource(request)
    except ProcurementApiError as exc:
        status = "erp_error"
        message = exc.message
        if exc.status_code == 404:
            message = "ERP 委外 AI 查询接口尚未启用：POST /api/ai/outsource/query。"
        elif exc.status_code in {401, 403} or _is_auth_error(message):
            status = "erp_auth_error"
            message = "ERP 登录 token 已失效，或当前用户没有委外 AI 查询权限。"
        return _error_result(
            request,
            status=status,
            message=message,
            errors=[
                {
                    "step": "erp.outsource.query",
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
            errors=[{"step": "erp.outsource.query", "error": str(exc)}],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接 ERP 委外查询接口失败：{exc}",
            errors=[{"step": "erp.outsource.query", "error": str(exc)}],
        )

    return _normalize_response(request, response)


def build_outsource_query_request(
    *,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    text = " ".join(part for part in (question, query or "") if part).strip()
    normalized_intent = _normalize_intent(intent) or _infer_intent(text)
    normalized_filters = _normalize_filters(filters)

    if not _has_primary_filter(normalized_filters):
        extracted = _extract_structured_filter(text)
        normalized_filters.update(extracted)

    if query and not _has_primary_filter(normalized_filters):
        keyword = _extract_keyword(query)
        if keyword:
            normalized_filters["keyword"] = keyword

    return {
        "intent": normalized_intent,
        "scope": "current_user",
        "question": question.strip(),
        "filters": normalized_filters,
        "pageNum": 1,
        "pageSize": 10,
        "readOnly": True,
    }


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data") if isinstance(response.get("data"), dict) else response
    orders = _first_list(data, "orders", "orderRows", "rows")
    batches = _first_list(data, "batches", "batchRows")
    projects = _first_list(data, "projects", "projectRows")
    suppliers = _first_list(data, "suppliers", "supplierRows")
    items = _first_list(data, "items", "details")
    total = data.get("total")
    return {
        "status": str(data.get("status") or "ok"),
        "message": data.get("message"),
        "intent": str(data.get("intent") or request.get("intent") or ""),
        "query": _display_query(request),
        "request": request,
        "scope": data.get("scope") if isinstance(data.get("scope"), dict) else {},
        "total": total if isinstance(total, int) else len(orders) + len(batches) + len(projects),
        "orders": [row for row in orders if isinstance(row, dict)],
        "batches": [row for row in batches if isinstance(row, dict)],
        "items": [row for row in items if isinstance(row, dict)],
        "projects": [row for row in projects if isinstance(row, dict)],
        "suppliers": [row for row in suppliers if isinstance(row, dict)],
        "matchResult": data.get("matchResult") if isinstance(data.get("matchResult"), dict) else None,
        "pendingSummary": data.get("pendingSummary") if isinstance(data.get("pendingSummary"), dict) else {},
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
        "message": message,
        "intent": request.get("intent"),
        "query": _display_query(request),
        "request": request,
        "scope": {},
        "total": 0,
        "orders": [],
        "batches": [],
        "items": [],
        "projects": [],
        "suppliers": [],
        "matchResult": None,
        "pendingSummary": {},
        "errors": errors or [],
    }


def _normalize_intent(value: str | None) -> str | None:
    normalized = (value or "").strip()
    return normalized if normalized in SUPPORTED_INTENTS else None


def _infer_intent(text: str) -> str:
    normalized = text.lower()
    if any(keyword in normalized for keyword in ("匹配", "加工商", "候选", "询价")):
        return "list_match_suppliers"
    if any(keyword in normalized for keyword in ("待决策", "待处理", "待发单")):
        return "list_pending_projects"
    if "批次" in normalized:
        return "batch_detail" if any(keyword in normalized for keyword in ("详情", "明细")) else "list_batches"
    if "模" in normalized and MOLD_CODE_RE.search(text):
        return "list_mold_outsource"
    if any(keyword in normalized for keyword in ("详情", "明细", "跟踪")):
        return "order_detail"
    return "list_orders"


def _normalize_filters(filters: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(filters, dict):
        return {}
    aliases = {
        "orderNo": "orderNo",
        "order_no": "orderNo",
        "outsourceOrderNo": "orderNo",
        "batchNo": "batchNo",
        "batch_no": "batchNo",
        "projectNo": "projectNo",
        "project_no": "projectNo",
        "moldNo": "moldNo",
        "mold_no": "moldNo",
        "supplierId": "supplierId",
        "partnerId": "supplierId",
        "supplierName": "keyword",
        "keyword": "keyword",
        "status": "statusText",
        "statusText": "statusText",
        "status_text": "statusText",
        "outsourceScope": "outsourceScope",
        "scope": "outsourceScope",
    }
    normalized: dict[str, str] = {}
    for raw_key, raw_value in filters.items():
        key = aliases.get(str(raw_key))
        if not key:
            continue
        value = _normalize_query(str(raw_value or ""))
        if not value:
            continue
        normalized[key] = value[:80]
    return normalized


def _extract_structured_filter(text: str) -> dict[str, str]:
    order_match = OUTSOURCE_ORDER_RE.search(text)
    if order_match:
        return {"orderNo": order_match.group(0).upper()}
    project_match = PROJECT_CODE_RE.search(text)
    if project_match:
        return {"projectNo": project_match.group(0).upper()}
    mold_match = MOLD_CODE_RE.search(text)
    if mold_match:
        return {"moldNo": mold_match.group(0)}
    return {}


def _has_primary_filter(filters: dict[str, Any]) -> bool:
    return any(
        str(filters.get(key) or "").strip()
        for key in ("orderNo", "batchNo", "projectNo", "moldNo", "keyword")
    )


def _extract_keyword(query: str) -> str | None:
    keyword = _normalize_query(query)
    for stopword in sorted(QUERY_STOPWORDS, key=len, reverse=True):
        keyword = keyword.replace(stopword, " ")
    keyword = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", keyword)
    keyword = " ".join(keyword.split())
    return keyword[:80] or None


def _normalize_query(value: str) -> str:
    return " ".join(str(value or "").strip().split())[:120]


def _display_query(request: dict[str, Any]) -> str:
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    for key in ("orderNo", "batchNo", "projectNo", "moldNo", "keyword", "statusText"):
        value = str(filters.get(key) or "").strip()
        if value:
            return value
    return "当前用户可见委外记录"


def _first_list(payload: dict[str, Any], *keys: str) -> list[Any]:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, list):
            return value
    return []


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
