"""Read-only procurement query skill backed by the ERP current-user API."""

from __future__ import annotations

import re
from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])PO[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
SOURCE_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PO|PR|M)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)

DETAIL_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
DISPATCH_KEYWORDS = ("供应商", "询价", "报价", "接单", "协同", "派发", "回复")
LIST_KEYWORDS = ("我的", "当前", "最近", "列表", "哪些", "全部", "所有")
QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "看",
    "一下",
    "帮我",
    "请",
    "我",
    "我的",
    "当前",
    "关联的",
    "关联",
    "有关的",
    "有关",
    "相关的",
    "相关",
    "负责的",
    "负责",
    "最近",
    "全部",
    "全部的",
    "所有",
    "所有的",
    "列表",
    "有没有",
    "哪些",
    "有",
    "采购订单",
    "采购单",
    "采购",
    "订单",
    "订单明细",
    "明细",
    "详情",
    "状态",
    "进度",
    "跟单",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
    "送货",
    "入库",
    "发货",
    "交货",
    "还有多少",
    "多少",
    "待交付",
    "待交货",
    "未完成",
    "没干完",
    "未发货",
    "没交完",
    "是否",
)

SUPPORTED_INTENTS = {
    "list_orders",
    "order_detail",
    "list_dispatches",
    "dispatch_detail",
}


def run_procurement_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query ERP procurement records scoped to the current ERP user."""

    normalized_query = _normalize_query(query or "") or None
    request = build_procurement_query_request(
        question=question,
        query=normalized_query,
        intent=intent,
        filters=filters,
    )
    if request.get("intent") == "order_detail" and not request.get("filters", {}).get("orderNo"):
        return _error_result(
            request,
            status="missing_order_no",
            message="查询订单明细需要提供具体采购订单号，例如 PO20260606002。",
        )

    if not (base_url or "").strip():
        return _error_result(
            request,
            status="missing_config",
            message=(
                "已识别为采购查询，但尚未配置 ERP 地址。请设置 PROCUREMENT_BASE_URL，"
                "并指向提供 /api/ai/procurement/query 的 ERP 后端。"
            ),
        )
    if not (token or "").strip():
        return _error_result(
            request,
            status="missing_token",
            message=(
                "已识别为采购查询，但没有可用的 ERP 登录 token。当前用户订单查询必须使用 ERP "
                "当前登录态过滤，不能用 Agent 本地用户 ID 代替。"
            ),
        )

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_procurement(request)
    except ProcurementApiError as exc:
        message = exc.message
        status = "erp_error"
        if exc.status_code == 404:
            message = "ERP 当前用户采购查询接口尚未实现：POST /api/ai/procurement/query。"
        elif exc.status_code in {401, 403} or _is_erp_auth_error(message):
            status = "erp_auth_error"
            message = (
                "ERP 登录 token 已失效或不是 ERP 的 Admin-Token。请在 ERP 重新登录，"
                "再把新的 Admin-Token 写入 Agent 的 agent-erp-token 后重试。"
            )
        return _error_result(
            request,
            status=status,
            message=message,
            errors=[
                {
                    "step": "erp.procurement.query",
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
            errors=[{"step": "erp.procurement.query", "error": str(exc)}],
        )
    except httpx.HTTPError as exc:
        return _error_result(
            request,
            status="connection_error",
            message=f"连接 ERP 查询接口失败：{exc}",
            errors=[{"step": "erp.procurement.query", "error": str(exc)}],
        )

    return _normalize_response(request, response)


def build_procurement_query_request(
    *,
    question: str,
    query: str | None = None,
    intent: str | None = None,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the ERP current-user query payload from a conversational question."""

    text = " ".join(part for part in (question, query or "") if part).strip()
    normalized_intent = _normalize_intent(intent) or _infer_intent(text)
    code = _extract_code(text)
    normalized_filters = _normalize_filters(filters)

    if code:
        if normalized_intent in {"list_dispatches", "dispatch_detail"}:
            normalized_filters.setdefault("sourceNo", code)
        else:
            normalized_filters.setdefault("orderNo", code)
    elif query and not _has_primary_filter(normalized_filters):
        query_keyword = _extract_keyword(query)
        if query_keyword:
            normalized_filters["keyword"] = query_keyword

    status_text = _extract_status_text(text)
    if status_text and "statusText" not in normalized_filters:
        normalized_filters["statusText"] = status_text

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
    intent = str(request.get("intent") or "")
    scope = _first_dict(response, "scope")
    total = _first_value(response, "total")
    orders: list[dict[str, Any]] = []
    dispatches: list[dict[str, Any]] = []
    delivery_plans: list[dict[str, Any]] = []
    arrivals: list[dict[str, Any]] = []
    inbounds: list[dict[str, Any]] = []

    if intent in {"order_detail", "list_orders"}:
        order = _first_dict(response, "order", "purchaseOrder")
        if order:
            orders = [order]
        else:
            orders = _first_list(response, "orders", "rows", "items", "records")

        details = _first_list(response, "details", "detailList", "orderDetails")
        if details:
            if orders:
                orders[0] = {**orders[0], "details": details}
            else:
                order_no = request.get("filters", {}).get("orderNo")
                orders = [{"orderNo": order_no or request.get("question"), "details": details}]

    if intent in {"dispatch_detail", "list_dispatches"}:
        dispatch = _first_dict(response, "dispatch", "task")
        if dispatch:
            dispatches = [dispatch]
        else:
            dispatches = _first_list(response, "dispatches", "rows", "items", "records")

    delivery_plans = _first_list(response, "deliveryPlans", "delivery_plans")
    arrivals = _first_list(response, "arrivals", "arrivalConfirms")
    inbounds = _first_list(response, "inbounds", "inboundRecords")

    return {
        "query": _display_query(request),
        "status": "ok",
        "intent": intent,
        "request": request,
        "scope": scope,
        "total": total,
        "orders": orders,
        "dispatches": dispatches,
        "deliveryPlans": delivery_plans,
        "arrivals": arrivals,
        "inbounds": inbounds,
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
        "query": _display_query(request),
        "status": status,
        "intent": request.get("intent"),
        "request": request,
        "scope": {},
        "total": 0,
        "message": message,
        "orders": [],
        "dispatches": [],
        "deliveryPlans": [],
        "arrivals": [],
        "inbounds": [],
        "errors": errors or [],
    }


def _infer_intent(text: str) -> str:
    normalized = text.lower()
    has_dispatch = any(keyword in normalized for keyword in DISPATCH_KEYWORDS)
    has_detail = any(keyword in normalized for keyword in DETAIL_KEYWORDS)
    has_order_code = bool(ORDER_CODE_RE.search(text))
    has_source_code = bool(SOURCE_CODE_RE.search(text))

    if has_dispatch and (has_detail or has_source_code):
        return "dispatch_detail"
    if has_dispatch:
        return "list_dispatches"
    if has_detail or has_order_code:
        return "order_detail"
    if any(keyword in normalized for keyword in LIST_KEYWORDS):
        return "list_orders"
    return "list_orders"


def _extract_code(text: str) -> str | None:
    order_match = ORDER_CODE_RE.search(text)
    if order_match:
        return order_match.group(0)
    source_match = SOURCE_CODE_RE.search(text)
    if source_match:
        return source_match.group(0)
    return None


def _extract_status_text(text: str) -> str | None:
    for candidate in (
        "待接单",
        "已接单",
        "拒单",
        "待报价",
        "已报价",
        "待入库",
        "已入库",
        "待交付",
        "待交货",
        "未完成",
        "没干完",
        "未发货",
        "没交完",
        "延期",
        "超时",
    ):
        if candidate in text:
            return candidate
    return None


def _normalize_query(value: str) -> str:
    query = value.strip()
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    return " ".join(query.split())[:120]


def _normalize_intent(value: str | None) -> str | None:
    normalized = (value or "").strip()
    return normalized if normalized in SUPPORTED_INTENTS else None


def _normalize_filters(filters: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(filters, dict):
        return {}
    aliases = {
        "order_no": "orderNo",
        "orderNo": "orderNo",
        "source_no": "sourceNo",
        "sourceNo": "sourceNo",
        "keyword": "keyword",
        "supplier": "keyword",
        "supplierName": "keyword",
        "projectNo": "keyword",
        "project_no": "keyword",
        "moldNo": "keyword",
        "mold_no": "keyword",
        "status": "statusText",
        "statusText": "statusText",
        "status_text": "statusText",
    }
    normalized: dict[str, str] = {}
    for raw_key, raw_value in filters.items():
        key = aliases.get(str(raw_key))
        if not key:
            continue
        value = _normalize_query(str(raw_value or ""))
        if not value:
            continue
        if key == "keyword":
            value = _extract_keyword(value) or ""
            if not value:
                continue
        normalized[key] = value[:80]
    return normalized


def _has_primary_filter(filters: dict[str, Any]) -> bool:
    return any(filters.get(key) for key in ("orderNo", "sourceNo", "keyword"))


def _extract_keyword(query: str) -> str | None:
    keyword = _normalize_query(query)
    for stopword in sorted(QUERY_STOPWORDS, key=len, reverse=True):
        keyword = keyword.replace(stopword, " ")
    keyword = " ".join(keyword.split())
    if not keyword:
        return None
    if len(keyword) <= 1:
        return None
    return keyword[:80]


def _is_erp_auth_error(message: str) -> bool:
    return any(
        keyword in message
        for keyword in (
            "用户token已失效",
            "用户未登录",
            "请先完成登录",
            "请重新登录",
            "token已失效",
            "token不合法",
        )
    )


def _display_query(request: dict[str, Any]) -> str:
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    for key in ("orderNo", "sourceNo", "keyword"):
        value = filters.get(key)
        if value not in (None, ""):
            return str(value)
    intent = str(request.get("intent") or "")
    if intent == "order_detail":
        return "最近采购订单明细"
    if intent in {"list_dispatches", "dispatch_detail"}:
        return "供应商协同任务"
    return "最近采购订单"


def _first_dict(data: dict[str, Any], *keys: str) -> dict[str, Any]:
    for key in keys:
        value = data.get(key)
        if isinstance(value, dict):
            return value
    nested = data.get("data")
    if isinstance(nested, dict):
        return _first_dict(nested, *keys)
    return {}


def _first_list(data: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    for key in keys:
        value = data.get(key)
        if isinstance(value, list):
            return _list_dicts(value)
    nested = data.get("data")
    if isinstance(nested, list):
        return _list_dicts(nested)
    if isinstance(nested, dict):
        return _first_list(nested, *keys)
    return []


def _first_value(data: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in data:
            return data.get(key)
    nested = data.get("data")
    if isinstance(nested, dict):
        return _first_value(nested, *keys)
    return None


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
