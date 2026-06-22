"""采购查询上下文续问与明细查询判断。"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from backend.app.modules.procurement.adapters.query_intent_keywords import (
    PROCUREMENT_CODE_RE,
    PROCUREMENT_ORDER_CODE_RE,
    detail_content_requested,
    extract_procurement_query,
    has_procurement_intent,
    has_procurement_query_action,
)
from backend.app.modules.procurement.adapters.query_intent_utils import (
    first_non_empty,
    list_dicts,
)

UTC = timezone.utc


def resolve_procurement_followup_query(
    session_state: dict[str, Any],
    content: str,
    query: str,
) -> str:
    if PROCUREMENT_CODE_RE.search(query):
        return query
    if PROCUREMENT_CODE_RE.search(content):
        return query
    if is_procurement_order_list_request(content):
        return query
    if not is_procurement_followup_query(content, query):
        return query

    context = session_state.get("procurement_query_context")
    if not isinstance(context, dict):
        return query
    order_no = str(context.get("orderNo") or "").strip()
    if not order_no:
        return query
    return order_no


def is_procurement_order_list_request(content: str) -> bool:
    normalized = content.strip().lower()
    if PROCUREMENT_CODE_RE.search(normalized):
        return False
    if not any(keyword in normalized for keyword in ("采购订单", "采购单", "订单")):
        return False
    list_scope_keywords = ("所有", "全部", "列表", "有哪些", "哪些", "我的", "当前", "最近")
    if any(keyword in normalized for keyword in list_scope_keywords):
        return True
    return extract_procurement_query(content) == ""


def is_procurement_followup_query(content: str, query: str) -> bool:
    normalized = f"{content} {query}".lower()
    reference_markers = ("这个", "这张", "上一", "上一个", "上一张", "刚刚", "前面", "上面")
    topic_markers = ("发货", "送货", "交货", "到货", "入库", "状态", "进度")
    return any(marker in normalized for marker in reference_markers) and any(
        marker in normalized for marker in topic_markers
    )


def detail_query_missing_explicit_order_no(content: str, query: str) -> bool:
    combined = f"{content} {query}".strip()
    if user_supplied_order_code(content, query):
        return False
    if not detail_content_requested(combined):
        return False
    return has_procurement_intent(combined) or has_procurement_query_action(combined)


def user_supplied_order_code(content: str, query: str) -> bool:
    if PROCUREMENT_ORDER_CODE_RE.search(content):
        return True
    query_match = PROCUREMENT_ORDER_CODE_RE.search(query)
    if not query_match:
        return False
    normalized_content = re.sub(r"[^A-Za-z0-9]", "", content).upper()
    normalized_query_code = re.sub(r"[^A-Za-z0-9]", "", query_match.group(0)).upper()
    return bool(normalized_query_code and normalized_query_code in normalized_content)


def query_question(result: dict[str, Any]) -> str:
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    return str(request.get("question") or result.get("query") or "")


def query_has_order_filter(result: dict[str, Any]) -> bool:
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    order_no = filters.get("orderNo") or filters.get("purchaseOrderNo")
    return order_no not in (None, "")


def query_detail_content_allowed(result: dict[str, Any]) -> bool:
    question = query_question(result)
    return detail_content_requested(question) and query_has_order_filter(result)


def query_context_patch(result: dict[str, Any]) -> dict[str, Any]:
    orders = list_dicts(result.get("orders"))
    if not orders:
        return {}
    order_no = first_non_empty(orders[0], "orderNo", "purchaseOrderNo")
    if not order_no:
        return {}
    context = {
        "orderNo": str(order_no),
        "intent": result.get("intent"),
        "query": result.get("query"),
        "updatedAt": datetime.now(UTC).isoformat(),
    }
    return {"procurement_query_context": context}
