"""采购查询 assistant 文本的通用片段。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_widget_rules import (
    PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT,
)
from backend.app.modules.procurement.adapters.query_widget_utils import first_non_empty


def query_scope_text(query: str, filters: dict[str, Any]) -> str:
    if filters:
        return f"与“{query}”"
    return "当前用户可见范围内"


def query_intro(
    query: str,
    filters: dict[str, Any],
    orders: list[dict[str, Any]],
    dispatches: list[dict[str, Any]],
    total: Any,
) -> str:
    total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
    scope_text = query_scope_text(query, filters)
    if orders:
        suffix = (
            f"，先列出前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 张。"
            "订单较多，可以继续按状态筛选，例如查看交付中订单。"
            if total_count > PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT
            else "。"
        )
        return f"我查到{scope_text}有 {total_count} 张采购订单{suffix}"
    if dispatches:
        return f"我查到{scope_text}有 {len(dispatches)} 条供应商协同任务。"
    return f"我查到{scope_text}有相关采购记录。"


def compact_order_details(details: list[dict[str, Any]]) -> str:
    sample = []
    for detail in details[:3]:
        name = first_non_empty(detail, "materialName", "itemName", "partName", "name")
        spec = first_non_empty(detail, "specification", "spec", "model")
        quantity = first_non_empty(detail, "quantity", "qty")
        unit = first_non_empty(detail, "unit")
        quantity_text = f"{quantity}{unit or ''}" if quantity not in (None, "") else None
        sample.append(
            " / ".join(str(value) for value in (name, spec, quantity_text) if value not in (None, ""))
        )
    detail_text = "；".join(item for item in sample if item) or "未返回"
    if len(details) > 3:
        return f"  明细共 {len(details)} 项，先看 3 项：{detail_text}。"
    return f"  明细：{detail_text}。"


def compact_status_errors(errors: list[dict[str, Any]]) -> str:
    return "；".join(str(error.get("step") or error.get("error") or error) for error in errors[:3])
