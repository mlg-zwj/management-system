"""供应商视角采购查询 assistant 文本。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_message_parts import compact_status_errors
from backend.app.modules.procurement.adapters.query_widget_rules import (
    PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT,
)
from backend.app.modules.procurement.adapters.query_widget_utils import first_non_empty, list_dicts


def supplier_query_message(
    *,
    query: str,
    orders: list[dict[str, Any]],
    total: Any,
    errors: list[dict[str, Any]],
) -> str:
    if not orders:
        message = "当前没有查到待交付完成的订单。"
        if errors:
            message += f" 部分接口返回异常：{compact_status_errors(errors)}。"
        return message

    total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
    lines = [f"当前有 {total_count} 个订单待交付完成。"]
    for order in orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]:
        order_no = first_non_empty(order, "orderNo", "purchaseOrderNo") or "未返回订单号"
        delivery_status = first_non_empty(order, "deliveryStatus", "delivery_status") or "未返回交货状态"
        remaining = first_non_empty(
            order,
            "remainingQuantity",
            "unfinishedQuantity",
            "remainingQty",
            "unfinishedQty",
        )
        expected_date = first_non_empty(order, "expectedDate", "expectedDeliveryDate")
        fragments = [f"- {order_no}：{delivery_status}"]
        if remaining not in (None, ""):
            fragments.append(f"剩余未完成数量 {remaining}")
        if expected_date not in (None, ""):
            fragments.append(f"预计交期 {expected_date}")
        lines.append("；".join(fragments) + "。")
        details = list_dicts(order.get("details"))
        if details:
            lines.append("  物料发货状态：")
            for detail in details[:5]:
                lines.append(supplier_detail_delivery_line(detail))
    displayed_count = min(len(orders), PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT)
    if total_count > displayed_count:
        lines.append(
            f"仅展示前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 个待交付完成的订单，"
            "可以继续按状态或订单号筛选。"
        )
    if errors:
        lines.append(f"部分接口返回异常：{compact_status_errors(errors)}。")
    return "\n".join(lines)


def supplier_detail_delivery_line(detail: dict[str, Any]) -> str:
    material = first_non_empty(detail, "materialName", "partName", "name") or "未返回物料"
    material_no = first_non_empty(detail, "materialNo", "partNo")
    detail_status = first_non_empty(detail, "deliveryStatus", "delivery_status") or "未返回发货状态"
    quantity = first_non_empty(detail, "quantity", "qty")
    delivered = first_non_empty(detail, "deliveredQuantity", "deliveredQty")
    detail_remaining = first_non_empty(
        detail,
        "remainingQuantity",
        "unfinishedQuantity",
        "remainingQty",
        "unfinishedQty",
    )
    fragments = [f"  - {material}"]
    if material_no not in (None, ""):
        fragments.append(f"编号 {material_no}")
    fragments.append(detail_status)
    if quantity not in (None, ""):
        fragments.append(f"订单数量 {quantity}")
    if delivered not in (None, ""):
        fragments.append(f"已发货 {delivered}")
    if detail_remaining not in (None, ""):
        fragments.append(f"未发货 {detail_remaining}")
    return "；".join(fragments) + "。"
