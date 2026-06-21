"""采购流程追踪的对话查询适配。"""

from __future__ import annotations

import re
from typing import Any

from backend.app.modules.procurement.tracing.service import ProcurementTraceAccessContext

TRACE_QUERY_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PO|PR|M|DESIGN)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)

TRACE_QUERY_KEYWORDS = (
    "流程追踪",
    "流程链",
    "采购进度",
    "采购到哪",
    "到哪了",
    "到哪里了",
    "现在谁",
    "谁在处理",
    "谁处理",
    "卡在哪",
    "卡住",
    "下一步",
    "哪个零件",
    "已下单",
    "下单了吗",
    "还在询价",
    "询价中",
    "接单了吗",
    "有没有接单",
    "发货了吗",
    "有没有发货",
    "有异常吗",
    "有没有异常",
)

TRACE_QUERY_STOPWORDS = (
    "流程追踪",
    "流程链",
    "采购进度",
    "采购",
    "采购申请",
    "设计上传",
    "设计",
    "上传",
    "到哪了",
    "到哪里了",
    "到哪",
    "到哪里",
    "现在",
    "谁在处理",
    "谁处理",
    "谁",
    "处理",
    "卡在哪",
    "卡住",
    "下一步",
    "哪个",
    "零件",
    "已经",
    "有没有",
    "有",
    "了吗",
    "吗",
    "已下单",
    "下单",
    "还在",
    "询价中",
    "询价",
    "接单",
    "发货",
    "异常",
    "供应商",
    "这个",
    "这条",
    "我",
    "我的",
    "帮我",
    "请",
    "查一下",
    "查询",
    "查看",
    "看一下",
    "看看",
)

ROLE_LABELS = {
    "design_user": "设计人员",
    "design_manager": "设计主管",
    "purchase_user": "采购人员",
    "purchase_manager": "采购主管",
    "supplier": "供应商",
    "warehouse_user": "仓库",
}


def should_query_procurement_trace(content: str, payload: dict[str, Any] | None = None) -> bool:
    structured = payload if isinstance(payload, dict) else {}
    if str(structured.get("trace") or "").strip().lower() in {"1", "true", "yes"}:
        return True
    text = str(content or "").strip().lower()
    if not text:
        return False
    return any(keyword.lower() in text for keyword in TRACE_QUERY_KEYWORDS)


def procurement_trace_query_text(
    *,
    content: str,
    routed_query: str | None = None,
    filters: dict[str, Any] | None = None,
) -> str:
    structured = filters if isinstance(filters, dict) else {}
    for key in (
        "requestNo",
        "request_no",
        "orderNo",
        "order_no",
        "moldNo",
        "mold_no",
        "partNo",
        "part_no",
        "designOrderId",
        "design_order_id",
        "externalRequestId",
    ):
        value = _str_or_none(structured.get(key))
        if value:
            return value
    for value in TRACE_QUERY_CODE_RE.findall(
        " ".join(item for item in (routed_query or "", content) if item)
    ):
        return value.strip()
    query = _str_or_none(routed_query) or _strip_trace_stopwords(content)
    return query[:80]


def trace_access_context_for_role(
    *,
    active_role_key: str | None = None,
    actor_role: str | None = None,
) -> ProcurementTraceAccessContext:
    normalized_role = normalize_trace_role(active_role_key) or normalize_trace_role(actor_role)
    is_admin = normalize_trace_role(actor_role) in {"admin", "dev"} and not normalized_role
    is_supplier = normalized_role == "supplier" or normalize_trace_role(actor_role) == "supplier"
    role_keys = (normalized_role,) if normalized_role else ()
    return ProcurementTraceAccessContext(
        is_admin=is_admin,
        is_supplier=is_supplier,
        allowed_role_keys=role_keys,
        actor_role_key=normalized_role or normalize_trace_role(actor_role) or None,
    )


def procurement_trace_query_message(
    *,
    traces: list[Any],
    query: str,
    limit: int = 5,
) -> str:
    normalized_query = _str_or_none(query)
    if not traces:
        if normalized_query:
            return (
                f"没有找到与“{normalized_query}”匹配的采购流程追踪。"
                "可以换设计单号、模号、采购申请号、订单号或零件号再查。"
            )
        return "当前没有可见的采购流程追踪。"

    lines = [f"找到 {len(traces)} 条采购流程追踪："]
    for index, trace in enumerate(traces[:limit], start=1):
        identifiers = _trace_identifiers(trace)
        status = _str_or_none(getattr(trace, "current_status_label", None)) or "状态已更新"
        role = role_label(getattr(trace, "responsible_role", None))
        next_action = _str_or_none(getattr(trace, "next_action", None))
        blocker = _str_or_none(getattr(trace, "blocker", None))
        details = [f"当前责任：{role}"]
        if blocker:
            details.append(f"阻塞点：{blocker}")
        elif next_action:
            details.append(f"下一步：{next_action}")
        steps = _trace_flow_steps(trace)
        if steps:
            details.append(f"流程链：{steps}")
        lines.append(f"{index}. {identifiers}：{status}；{'；'.join(details)}")
    if len(traces) > limit:
        lines.append(
            f"还有 {len(traces) - limit} 条结果，"
            "可以用更具体的设计单号、模号、申请号或订单号缩小范围。"
        )
    return "\n".join(lines)


def normalize_trace_role(value: Any) -> str:
    role = str(value or "").strip().lower()
    if role in {"designer", "design_staff", "entrust_designer", "entrust_design_user"}:
        return "design_user"
    if role in {
        "design_supervisor",
        "design_approver",
        "entrust_design_approver",
        "entrust_design_manager",
    }:
        return "design_manager"
    if role in {"buyer", "purchase", "purchaser", "purchase_staff", "entrust_purchaser"}:
        return "purchase_user"
    if role in {"purchase_supervisor", "procurement_manager", "entrust_purchase_manager"}:
        return "purchase_manager"
    if role in {
        "vendor",
        "supplier_user",
        "supplier_manager",
        "entrust_supplier",
        "entrust_supplier_user",
    }:
        return "supplier"
    if role in {"warehouse", "warehouse_staff"}:
        return "warehouse_user"
    return role


def role_label(value: Any) -> str:
    normalized = normalize_trace_role(value)
    return ROLE_LABELS.get(normalized, normalized or "待确认")


def _trace_identifiers(trace: Any) -> str:
    identifiers = getattr(trace, "identifiers", {}) or {}
    if not isinstance(identifiers, dict):
        identifiers = {}
    parts = [
        ("模号", identifiers.get("moldNo")),
        ("零件", identifiers.get("partNo")),
        ("申请", identifiers.get("requestNo")),
        ("订单", identifiers.get("orderNo")),
        ("设计", identifiers.get("designOrderId")),
    ]
    visible = [f"{label} {value}" for label, value in parts if _str_or_none(value)]
    return " / ".join(visible) or _str_or_none(getattr(trace, "trace_key", None)) or "当前流程"


def _trace_flow_steps(trace: Any) -> str:
    events = getattr(trace, "events", []) or []
    labels: list[str] = []
    for event in events:
        label = _str_or_none(getattr(event, "status_label", None))
        if not label and isinstance(event, dict):
            label = _str_or_none(event.get("status_label") or event.get("statusLabel"))
        if label and (not labels or labels[-1] != label):
            labels.append(label)
    if len(labels) > 8:
        labels = [*labels[:2], "...", *labels[-5:]]
    return " -> ".join(labels)


def _strip_trace_stopwords(content: str) -> str:
    query = str(content or "").strip()
    for keyword in TRACE_QUERY_STOPWORDS:
        query = query.replace(keyword, " ")
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    return " ".join(query.split())


def _str_or_none(value: Any) -> str:
    text = str(value or "").strip()
    return text or ""
