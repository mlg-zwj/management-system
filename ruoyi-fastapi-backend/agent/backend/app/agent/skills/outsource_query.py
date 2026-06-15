"""Read-only outsource query skill backed by the ERP current-user API."""

from __future__ import annotations

import re
from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

BATCH_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])WWB[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:EO-\d+[^\s，,。.?？]*|(?:WW|WO|OS)[A-Za-z0-9_.-]{2,})(?![A-Za-z0-9_.-])",
    re.I,
)
GENERIC_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])[A-Z]{2,}[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)

DETAIL_KEYWORDS = ("明细", "详情", "物料", "零件", "工序", "规格", "数量", "跟踪", "进度")
BATCH_KEYWORDS = ("批次", "批量", "WWB")
LIST_KEYWORDS = ("我的", "当前", "最近", "列表", "哪些", "全部", "所有", "现在")
OUTSOURCE_LIST_OBJECT_KEYWORDS = (
    "委外",
    "委外工单",
    "委外单",
    "委外批次",
    "工单",
    "单子",
    "订单",
    "批次",
    "项目",
)
ACTIVE_OUTSOURCE_KEYWORDS = (
    "正在委外",
    "进行中",
    "在途",
    "正在做",
    "正在加工",
    "执行中",
)
OUTSOURCE_LIST_SCOPE_KEYWORDS = (
    "所有",
    "全部",
    "列表",
    "有哪些",
    "哪些",
    "我的",
    "当前",
    "最近",
    "现在",
    "查一下",
    "查看",
    "查",
    "看一下",
    "看看",
)
OUTSOURCE_STATUS_PHRASES = (
    "已发单",
    "已发单的",
    "生产中",
    "待发单",
    "待发单的",
    "已完成",
    "已取消",
    "外出去",
    "发出去了",
    "发外了",
    "发出去",
    "执行中",
)
COLOQUIAL_STATUS_MAP = (
    ("外出去", "已发单"),
    ("发出去了", "已发单"),
    ("发外了", "已发单"),
    ("发出去", "已发单"),
    ("执行中", "生产中"),
)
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
    "我的",
    "当前",
    "最近",
    "全部",
    "全部的",
    "所有",
    "所有的",
    "列表",
    "有没有",
    "哪些",
    "有",
    "委外工单",
    "委外单",
    "委外",
    "工单",
    "批次",
    "批次明细",
    "明细",
    "详情",
    "状态",
    "进度",
    "供应商",
    "模具",
    "模具号",
    "项目",
    "项目号",
    "多少",
    "是否",
    "现在",
    "哪些",
    "哪些委外",
    "已发单",
    "已发单的",
    "生产中",
    "待发单",
    "待发单的",
    "外出去",
    "发出去了",
    "发外了",
    "发出去",
    "执行中",
    "订单",
    "单子",
    "正在委外",
    "进行中",
    "在途",
    "正在做",
    "正在加工",
)

SUPPORTED_INTENTS = {
    "list_orders",
    "list_active_orders",
    "order_detail",
    "list_batches",
    "batch_detail",
    "list_pending_projects",
    "list_projects",
    "list_match_suppliers",
    "list_mold_outsource",
    "list_project_quotations",
}

PROJECT_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])', re.I)
MOLD_NO_RE = re.compile(
    r'(?<![A-Za-z0-9_.-])M\d{4,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])',
    re.I,
)

PENDING_KEYWORDS = (
    "还没委外",
    "还没有委外",
    "没有委外",
    "未委外",
    "尚未委外",
    "还没发出",
    "尚未发出",
    "还没发外",
    "尚未发外",
    "没有发出",
    "未完成委外",
)

PROJECT_LIST_KEYWORDS = (
    "有多少项目",
    "多少项目",
    "几个项目",
    "项目有多少",
    "项目列表",
    "全部项目",
    "所有项目",
    "项目都",
    "有哪些项目",
    "哪些项目",
    "有多少委外",
    "多少委外",
    "几个委外",
    "有哪些委外",
    "哪些委外",
)

MATCH_KEYWORDS = (
    "加工商",
    "加工方",
    "候选",
    "匹配",
    "可询价",
    "询价对象",
)

QUOTATION_KEYWORDS = (
    "报价",
    "报价结果",
    "报价情况",
    "查看报价",
    "报价单",
    "询价结果",
    "询价回复",
    "报价多少",
    "多少钱",
    "定标",
    "比价",
)


def run_outsource_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    query: str | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Query ERP outsource records scoped to the current ERP user."""

    normalized_query = _normalize_query(query or "") or None
    if normalized_query and is_outsource_broad_list_request(normalized_query):
        normalized_query = None
    request = build_outsource_query_request(question=question, query=normalized_query)
    if request.get("intent") == "order_detail" and not _has_order_filter(request):
        return _error_result(
            request,
            status="missing_order_no",
            message="查询委外工单明细需要在消息里带上项目号、模具号或委外单号。",
        )
    if request.get("intent") == "batch_detail" and not _has_batch_filter(request):
        return _error_result(
            request,
            status="missing_batch_no",
            message="查询委外批次明细需要在消息里带上具体批次号、模具号或项目号。",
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
            message=(
                "已识别为委外查询，但没有可用的 ERP 登录 token。当前用户委外查询必须使用 ERP "
                "当前登录态过滤，不能用 CAI_GOU 本地用户 ID 代替。"
            ),
        )

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.query_outsource(request)
    except ProcurementApiError as exc:
        message = exc.message
        status = "erp_error"
        if exc.status_code == 404:
            message = "ERP 当前用户委外查询接口尚未实现：POST /api/ai/outsource/query。"
        elif exc.status_code in {401, 403} or _is_erp_auth_error(message):
            status = "erp_auth_error"
            message = (
                "ERP 登录 token 已失效或不是 ERP 的 Admin-Token。请在 ERP 重新登录，"
                "再把新的 Admin-Token 写入 CAI_GOU 的 platform1-erp-token 后重试。"
            )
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


def build_outsource_query_request(*, question: str, query: str | None = None) -> dict[str, Any]:
    """Build the ERP current-user outsource query payload from a conversational question."""

    question = question.strip()
    intent = _infer_intent(question)
    filters: dict[str, Any] = {}

    status_text = _extract_status_text(question)
    if status_text and intent != "list_active_orders":
        filters["statusText"] = status_text
    if intent == "list_active_orders":
        filters["activeOnly"] = True

    project_no = _extract_project_no(question)
    batch_code = _extract_batch_code(question)
    order_code = _extract_order_code(question)
    mold_no = _extract_mold_no(question)
    if batch_code:
        filters["batchNo"] = batch_code
    if order_code:
        filters["orderNo"] = order_code
    if project_no:
        filters["projectNo"] = project_no
    if mold_no:
        filters["moldNo"] = mold_no
    if _should_use_keyword_filter(intent=intent, question=question, query=query, filters=filters):
        search_text = (query or "").strip() or question
        query_keyword = _extract_keyword(search_text)
        if query_keyword and not _keyword_is_status_remnant(query_keyword, status_text):
            if intent in {"list_batches", "batch_detail"} and _looks_like_batch_code(query_keyword):
                filters["batchNo"] = query_keyword
            else:
                filters["keyword"] = query_keyword

    return {
        "intent": intent,
        "scope": "current_user",
        "question": question,
        "filters": filters,
        "pageNum": 1,
        "pageSize": 50,
        "readOnly": True,
    }


def is_outsource_broad_list_request(content: str) -> bool:
    """Return True when the user is asking for a scoped list, not a keyword search."""

    normalized = content.strip()
    if not normalized:
        return True
    if PROJECT_NO_RE.search(normalized) or MOLD_NO_RE.search(normalized):
        return False
    if BATCH_CODE_RE.search(normalized) or ORDER_CODE_RE.search(normalized):
        return False
    if any(keyword in normalized for keyword in PENDING_KEYWORDS):
        return False
    if any(keyword in normalized for keyword in MATCH_KEYWORDS) and "项目" in normalized:
        return False
    if _has_active_outsource_semantics(normalized):
        return True

    lower = normalized.lower()
    has_object = any(keyword in lower for keyword in OUTSOURCE_LIST_OBJECT_KEYWORDS)
    if not has_object:
        return False

    has_list_scope = any(keyword in lower for keyword in OUTSOURCE_LIST_SCOPE_KEYWORDS)
    has_status = any(keyword in normalized for keyword in OUTSOURCE_STATUS_PHRASES) or bool(
        _extract_status_text(normalized)
    )
    if has_list_scope:
        return True
    if has_status:
        return True

    remnant = _extract_keyword(normalized)
    if remnant is None:
        return True
    return _keyword_is_status_remnant(remnant, _extract_status_text(normalized))


def _should_use_keyword_filter(
    *,
    intent: str,
    question: str,
    query: str | None,
    filters: dict[str, Any],
) -> bool:
    if intent in {"list_pending_projects", "list_projects", "list_match_suppliers", "list_mold_outsource", "list_project_quotations"}:
        return False
    if any(filters.get(key) for key in ("batchNo", "orderNo", "moldNo", "projectNo", "statusText", "activeOnly")):
        return False
    if is_outsource_broad_list_request(question):
        return False
    routed = (query or "").strip()
    if routed and is_outsource_broad_list_request(routed):
        return False
    if routed:
        return True
    if intent in {"list_orders", "list_batches"}:
        remnant = _extract_keyword(question)
        return bool(
            remnant and not _keyword_is_status_remnant(remnant, filters.get("statusText"))
        )
    return intent == "order_detail"


def _keyword_is_status_remnant(keyword: str, status_text: str | None) -> bool:
    normalized = keyword.strip().replace(" ", "")
    if not normalized:
        return True
    if status_text:
        status_normalized = status_text.replace(" ", "")
        if normalized == status_normalized or normalized == f"{status_normalized}的":
            return True
    for phrase in OUTSOURCE_STATUS_PHRASES:
        if normalized == phrase.replace(" ", ""):
            return True
    colloquial_remnants = (
        "订单外出去",
        "外出去",
        "发出去了",
        "发外了",
        "发出去",
        "已发单的",
        "待发单的",
    )
    return normalized in {item.replace(" ", "") for item in colloquial_remnants}


def _normalize_response(request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "")
    scope = _first_dict(response, "scope")
    total = _first_value(response, "total")
    orders: list[dict[str, Any]] = []
    batches: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []

    if intent in {
        "order_detail",
        "list_orders",
        "list_active_orders",
        "list_pending_projects",
        "list_mold_outsource",
        "followup_progress",
        "list_exceptions",
    }:
        order = _first_dict(response, "order")
        if order:
            orders = [order]
        else:
            orders = _first_list(response, "orders", "rows", "items", "records")

    projects = _first_list(response, "projects", "entrustProjects", "pendingProjects")
    project = _first_dict(response, "project")
    if project and not projects:
        projects = [project]
    suppliers = _first_list(response, "suppliers", "matchedSuppliers")
    quotations = _first_list(response, "quotations")
    inquiries = _first_list(response, "inquiries")

    if intent in {"batch_detail", "list_batches"}:
        batch = _first_dict(response, "batch")
        if batch:
            batches = [batch]
        else:
            batches = _first_list(response, "batches", "rows", "items", "records")
        items = _first_list(response, "items", "batchItems", "details")
        if items and batches and "items" not in batches[0]:
            batches[0] = {**batches[0], "items": items}

    status = str(_first_value(response, "status") or "ok")
    backend_message = _first_value(response, "message")
    reminder_eligible = _first_value(response, "reminderEligible")
    followup_summary = _first_dict(response, "followupSummary")
    exceptions = _first_list(response, "exceptions")
    recent_messages = _first_list(response, "recentMessages")

    payload: dict[str, Any] = {
        "query": _display_query(request),
        "status": status,
        "intent": intent,
        "request": request,
        "scope": scope,
        "total": total,
        "orders": orders,
        "projects": projects,
        "suppliers": suppliers,
        "batches": batches,
        "items": items,
        "quotations": quotations,
        "inquiries": inquiries,
        "errors": [],
    }
    if backend_message not in (None, ""):
        payload["message"] = backend_message
    if reminder_eligible is not None:
        payload["reminderEligible"] = reminder_eligible
    if followup_summary:
        payload["followupSummary"] = followup_summary
    if exceptions:
        payload["exceptions"] = exceptions
    if recent_messages:
        payload["recentMessages"] = recent_messages
    return payload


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
        "projects": [],
        "batches": [],
        "items": [],
        "quotations": [],
        "inquiries": [],
        "errors": errors or [],
    }


def _is_mold_only_query(text: str, mold_no: str) -> bool:
    normalized = re.sub(r"\s+", "", text.strip())
    mold_normalized = re.sub(r"\s+", "", mold_no.strip())
    if not normalized or not mold_normalized:
        return False
    if normalized.upper() == mold_normalized.upper():
        return True
    remnant = normalized.upper().replace(mold_normalized.upper(), "")
    return remnant in {"", "。", "？", "?", "！", "!", ".", ","}


PROJECT_PROGRESS_HINTS = (
    "进度",
    "状态",
    "哪一步",
    "到哪",
    "环节",
    "阶段",
    "步骤",
    "已经到",
    "查看进度",
    "查进度",
)


def _infer_intent(text: str) -> str:
    normalized = text.lower()
    if PROJECT_NO_RE.search(text) and any(hint in text for hint in PROJECT_PROGRESS_HINTS):
        return "followup_progress"
    mold_no = _extract_mold_no(text)
    if mold_no and _is_mold_only_query(text, mold_no):
        return "list_mold_outsource"
    if any(keyword in normalized for keyword in PENDING_KEYWORDS):
        return "list_pending_projects"
    if "草稿" in normalized and any(token in normalized for token in ("委外", "项目", "订单", "工单")):
        return "list_pending_projects"
    if mold_no and any(
        token in normalized
        for token in ("委外", "项目", "工单", "单", "模", "模具", "显示", "查", "哪些", "有没有")
    ):
        return "list_mold_outsource"
    if PROJECT_NO_RE.search(text) and any(keyword in normalized for keyword in MATCH_KEYWORDS):
        return "list_match_suppliers"
    if any(keyword in normalized for keyword in MATCH_KEYWORDS) and "项目" in normalized:
        return "list_match_suppliers"
    has_batch = any(keyword in normalized for keyword in BATCH_KEYWORDS) or bool(BATCH_CODE_RE.search(text))
    has_detail = any(keyword in normalized for keyword in DETAIL_KEYWORDS)
    has_batch_code = bool(BATCH_CODE_RE.search(text))
    has_order_code = bool(ORDER_CODE_RE.search(text))

    if has_batch and (has_detail or has_batch_code):
        return "batch_detail"
    if has_batch:
        return "list_batches"
    if has_detail or has_order_code:
        return "order_detail"
    if _has_active_outsource_semantics(text):
        return "list_active_orders"
    if any(keyword in normalized for keyword in QUOTATION_KEYWORDS):
        return "list_project_quotations"
    if any(keyword in normalized for keyword in PROJECT_LIST_KEYWORDS):
        return "list_projects"
    # Generic outsourcing object keywords (委外/工单/项目/订单) default to
    # entrust_projects list — this is the primary data source for the user.
    if any(keyword in normalized for keyword in OUTSOURCE_LIST_OBJECT_KEYWORDS):
        return "list_projects"
    if any(keyword in normalized for keyword in LIST_KEYWORDS):
        return "list_projects"
    return "list_projects"


def _has_active_outsource_semantics(text: str) -> bool:
    normalized = text.strip()
    if not normalized:
        return False
    lower = normalized.lower()
    if any(keyword in lower for keyword in ACTIVE_OUTSOURCE_KEYWORDS):
        return True
    if "正在" in lower and any(
        token in lower for token in ("委外", "单子", "工单", "订单", "批次")
    ):
        return True
    return False


def _extract_batch_code(text: str) -> str | None:
    match = BATCH_CODE_RE.search(text)
    return match.group(0) if match else None


def _extract_order_code(text: str) -> str | None:
    if BATCH_CODE_RE.search(text):
        return None
    if _extract_mold_no(text):
        return None
    match = ORDER_CODE_RE.search(text)
    if match:
        return match.group(0)
    generic_match = GENERIC_CODE_RE.search(text)
    if generic_match and not generic_match.group(0).upper().startswith("WWB"):
        return generic_match.group(0)
    return None


def _extract_project_no(text: str) -> str | None:
    match = PROJECT_NO_RE.search(text)
    return match.group(0).upper() if match else None


def _extract_mold_no(text: str) -> str | None:
    normalized = text.strip()
    for pattern in (
        r'模号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
        r'模具号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
        r'模具\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
    ):
        match = re.search(pattern, normalized, re.I)
        if match:
            return match.group(1).upper()
    match = MOLD_NO_RE.search(normalized)
    return match.group(0).upper() if match else None


def _extract_status_text(text: str) -> str | None:
    for phrase, status in COLOQUIAL_STATUS_MAP:
        if phrase in text:
            return status
    for candidate in (
        "待发单",
        "已发单",
        "生产中",
        "已完成",
        "已取消",
        "草稿",
        "已导出",
        "已发外",
        "已发出",
        "已作废",
        "待检",
        "合格",
        "不合格",
    ):
        if candidate in text:
            return candidate
    return None


def _normalize_query(value: str) -> str:
    query = value.strip()
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    return " ".join(query.split())[:120]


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


def _looks_like_batch_code(value: str) -> bool:
    return bool(BATCH_CODE_RE.fullmatch(value.strip()))


def _has_order_filter(request: dict[str, Any]) -> bool:
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    return any(filters.get(key) not in (None, "") for key in ("orderNo", "keyword", "moldNo", "projectNo", "sourceNo"))


def _has_batch_filter(request: dict[str, Any]) -> bool:
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    return any(filters.get(key) not in (None, "") for key in ("batchNo", "keyword", "moldNo", "projectNo"))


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
    intent = str(request.get("intent") or "")
    status_text = filters.get("statusText")
    if intent == "list_active_orders":
        return "正在进行的委外工单"
    if status_text and intent == "list_orders":
        return f"状态 {status_text} 的委外工单"
    for key in ("orderNo", "batchNo", "keyword", "moldNo", "projectNo"):
        value = filters.get(key)
        if value not in (None, ""):
            return str(value)
    if intent == "list_pending_projects":
        return "尚未发出的委外项目/工单"
    if intent == "list_projects":
        return "全部委外项目"
    if intent == "list_match_suppliers":
        return "候选加工商"
    if intent == "list_project_quotations":
        return "报价结果"
    if intent == "list_mold_outsource":
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        mold_no = filters.get("moldNo")
        return str(mold_no) if mold_no else "指定模号委外"
    if intent == "batch_detail":
        return "最近委外批次明细"
    if intent == "list_batches":
        return "最近委外批次"
    if intent == "order_detail":
        return "最近委外工单明细"
    if intent == "list_orders":
        return "全部委外工单"
    if intent == "followup_progress":
        for key in ("orderNo", "projectNo", "keyword", "moldNo"):
            value = filters.get(key)
            if value not in (None, ""):
                return str(value)
        return "委外进度"
    if intent == "list_exceptions":
        for key in ("orderNo", "projectNo", "keyword"):
            value = filters.get(key)
            if value not in (None, ""):
                return str(value)
        return "委外异常"
    return "全部委外工单"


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
