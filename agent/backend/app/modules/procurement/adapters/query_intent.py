"""采购会话意图、附件识别和执行结果消息适配。"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypeVar

UTC = timezone.utc
PROCUREMENT_KEYWORDS = {
    "采购",
    "下单",
    "请购",
    "申购",
    "供应商",
    "到货",
    "入库",
    "设计上传",
    "钢板",
    "物料",
    "purchase",
    "procurement",
    "order",
}
PROCUREMENT_QUERY_ACTION_KEYWORDS = {
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "有哪些",
    "列表",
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
    "状态",
    "进度",
    "跟单",
    "是否",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪",
    "到哪里",
}
PROCUREMENT_QUERY_OBJECT_KEYWORDS = {
    "零件",
    "物料",
    "订单",
    "采购单",
    "采购订单",
    "送货",
    "入库",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
    "执行",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交完",
}
PROCUREMENT_QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查看",
    "查",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "我的",
    "我",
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
    "所有",
    "所有的",
    "全部",
    "全部的",
    "帮我",
    "请",
    "零件",
    "物料",
    "采购订单",
    "采购单",
    "订单",
    "状态",
    "进度",
    "跟单",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪了",
    "到哪里了",
    "到哪",
    "到哪里",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
)
PROCUREMENT_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PO|PR|M)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROCUREMENT_ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])PO[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROCUREMENT_FILE_EXTENSIONS = {".xls", ".xlsx", ".csv"}
PROCUREMENT_DETAIL_CONTENT_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
PROCUREMENT_DELIVERY_CONTENT_KEYWORDS = ("送货", "发货", "交货", "交付")
PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS = ("到货", "到达")
PROCUREMENT_INBOUND_CONTENT_KEYWORDS = ("入库", "仓库")

_AttachmentT = TypeVar("_AttachmentT")


def has_procurement_file(attachments: Sequence[Any], snapshot: Any) -> bool:
    if any(is_procurement_attachment(attachment) for attachment in attachments):
        return True
    latest_file = _snapshot_state(snapshot).get("latest_file")
    if isinstance(latest_file, dict):
        filename = str(
            latest_file.get("original_filename")
            or latest_file.get("stored_filename")
            or ""
        )
        return Path(filename).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
    return False


def procurement_token(
    primary_token: str | None,
    fallback_token: str | None,
) -> str | None:
    token = (primary_token or "").strip() or (fallback_token or "").strip()
    if not token:
        return None
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return token


def has_procurement_intent(content: str) -> bool:
    normalized = content.lower()
    return any(keyword.lower() in normalized for keyword in PROCUREMENT_KEYWORDS)


def explicit_procurement_followup_action_route(
    content: str,
    *,
    decision_factory: Callable[..., Any],
) -> Any:
    payload = extract_procurement_followup_payload(content)
    if not payload:
        return decision_factory(source="explicit")
    return decision_factory(
        skill_name="procurement_action.followup_status",
        payload=payload,
        source="explicit",
    )


def extract_procurement_followup_payload(content: str) -> dict[str, Any] | None:
    marker = "采购跟单payload："
    marker_index = content.find(marker)
    if marker_index < 0:
        return None
    payload_start = marker_index + len(marker)
    line = content[payload_start:].splitlines()[0].strip()
    if not line:
        return None
    try:
        parsed = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    action = str(parsed.get("action") or "").strip()
    event_type = str(parsed.get("eventType") or parsed.get("event_type") or "").strip()
    if (
        action not in {"send_inquiry", "report_exception"}
        and event_type not in {"followup_inquiry_sent", "followup_exception"}
    ):
        return None
    has_action_target = any(
        str(parsed.get(key) or "").strip()
        for key in (
            "dispatchId",
            "dispatch_id",
            "taskId",
            "task_id",
            "orderSupplierId",
            "order_supplier_id",
        )
    )
    if not has_action_target:
        return None
    return parsed


def fallback_has_procurement_query_intent(
    content: str,
    *,
    scheduling_order_code_re: re.Pattern[str] | None = None,
) -> bool:
    if scheduling_order_code_re is not None and scheduling_order_code_re.search(content):
        return False
    normalized = content.lower()
    has_action = any(
        keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS
    )
    has_object = any(
        keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_OBJECT_KEYWORDS
    )
    has_order_like_code = bool(PROCUREMENT_CODE_RE.search(normalized))
    return has_action and (has_object or has_order_like_code)


def extract_procurement_query(content: str) -> str:
    code_candidates = PROCUREMENT_CODE_RE.findall(content)
    if code_candidates:
        return code_candidates[0]

    query = content.strip()
    for keyword in PROCUREMENT_QUERY_STOPWORDS:
        query = query.replace(keyword, " ")
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    query = " ".join(query.split())
    return query[:80]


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
    reference_markers = (
        "这个",
        "这张",
        "上一",
        "上一个",
        "上一张",
        "刚刚",
        "前面",
        "上面",
    )
    topic_markers = (
        "发货",
        "送货",
        "交货",
        "到货",
        "入库",
        "状态",
        "进度",
    )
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


def has_procurement_query_action(content: str) -> bool:
    normalized = content.lower()
    return any(keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS)


def detail_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DETAIL_CONTENT_KEYWORDS)


def delivery_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DELIVERY_CONTENT_KEYWORDS)


def arrival_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS)


def inbound_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_INBOUND_CONTENT_KEYWORDS)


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
    orders = _list_dicts(result.get("orders"))
    if not orders:
        return {}
    order_no = _first_non_empty(orders[0], "orderNo", "purchaseOrderNo")
    if not order_no:
        return {}
    context = {
        "orderNo": str(order_no),
        "intent": result.get("intent"),
        "query": result.get("query"),
        "updatedAt": datetime.now(UTC).isoformat(),
    }
    return {"procurement_query_context": context}


def is_procurement_attachment(attachment: Any) -> bool:
    candidates = [
        _attachment_value(attachment, "original_filename"),
        _attachment_value(attachment, "relative_path"),
    ]
    return any(
        Path(candidate).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
        for candidate in candidates
        if candidate
    )


def resolve_procurement_attachment(
    snapshot: Any,
    attachments: Sequence[_AttachmentT],
    *,
    resolve_attachment_path: Callable[[Any, _AttachmentT], Path | None],
    attachment_factory: Callable[..., _AttachmentT],
) -> tuple[_AttachmentT, Path]:
    for attachment in attachments:
        resolved = resolve_attachment_path(snapshot, attachment)
        if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
            return attachment, resolved

    latest_file = _snapshot_state(snapshot).get("latest_file")
    if isinstance(latest_file, dict):
        fallback = attachment_factory(
            file_id=str(latest_file.get("file_id")) if latest_file.get("file_id") else None,
            relative_path=str(
                latest_file.get("effective_relative_path")
                or latest_file.get("relative_path")
                or ""
            ),
            original_filename=str(latest_file.get("original_filename") or ""),
        )
        resolved = resolve_attachment_path(snapshot, fallback)
        if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
            return fallback, resolved

    raise ValueError("已识别为采购流程，但没有找到可用于采购解析的 Excel/CSV 附件。")


def compact_procurement_result(result: dict[str, Any]) -> dict[str, Any]:
    orders = [
        {
            "orderId": order.get("orderId") or order.get("id"),
            "orderNo": order.get("orderNo") or order.get("purchaseOrderNo"),
            "supplierId": order.get("supplierId") or order.get("partnerId"),
            "supplierName": order.get("supplierName") or order.get("partnerName"),
        }
        for order in _list_dicts(result.get("orders"))
    ]
    latest_order = orders[0] if orders else None
    return {
        "workflow": "procurement",
        "requestId": result.get("request_id"),
        "requestNo": result.get("request_no"),
        "orders": orders,
        "latestOrder": latest_order,
        "decisionGroupCount": len(_list_dicts(result.get("decision_groups"))),
        "completed_at": datetime.now(UTC).isoformat(),
    }


def procurement_success_message(result: dict[str, Any]) -> str:
    request_no = result.get("requestNo") or "未返回"
    orders = _list_dicts(result.get("orders"))
    order_numbers = [
        str(order.get("orderNo"))
        for order in orders
        if order.get("orderNo")
    ]
    order_text = "、".join(order_numbers) if order_numbers else "未返回"
    return f"下单成功。采购申请号：{request_no}；采购订单号：{order_text}。"


def procurement_failure_message(exc: Exception) -> str:
    error = str(exc)
    if "langgraph is required" in error or "No module named 'langgraph'" in error:
        return (
            "已识别为采购流程，但执行失败：运行环境未安装 langgraph。"
            "请安装依赖并重启后端。"
        )
    if "404" in error or "Not Found" in error:
        return (
            "已识别为采购流程，但采购接口不存在或地址配置错误。"
            "请确认 PROCUREMENT_BASE_URL 指向真实采购系统后端，而不是当前聊天主系统；"
            "该后端必须提供 /design/upload/parse、/purchase/*、/material/* 接口。"
        )
    if "401" in error or "403" in error:
        return (
            "已识别为采购流程，但采购系统鉴权失败。"
            "请确认当前登录 token 能被采购系统识别，或改为配置采购系统专用 token。"
        )
    return f"已识别为采购流程，但执行失败：{error}"


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _snapshot_state(snapshot: Any) -> dict[str, Any]:
    state = getattr(snapshot, "state", None)
    return state if isinstance(state, dict) else {}


def _attachment_value(attachment: Any, key: str) -> Any:
    if isinstance(attachment, dict):
        return attachment.get(key)
    return getattr(attachment, key, None)
