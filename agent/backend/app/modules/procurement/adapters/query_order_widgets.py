"""采购订单查询 widget 构造。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_order_widget_rows import (
    order_list_widget_row,
    order_summary,
    order_widget_sections,
    order_widget_stats,
)
from backend.app.modules.procurement.adapters.query_widget_utils import list_dicts


def order_list_widget(
    *,
    orders: list[dict[str, Any]],
    available_count: int,
    total: Any,
    loose_delivery_plans: list[dict[str, Any]],
    loose_arrivals: list[dict[str, Any]],
    loose_inbounds: list[dict[str, Any]],
    include_details: bool,
    include_delivery: bool,
    include_arrivals: bool,
    include_inbounds: bool,
) -> dict[str, Any]:
    total_count = total if isinstance(total, int) and total >= available_count else available_count
    rows = [
        order_list_widget_row(
            order=order,
            index=index,
            delivery_plans=order_scoped_rows(
                order,
                key="deliveryPlans",
                loose_rows=loose_delivery_plans,
                available_count=available_count,
            ),
            arrivals=order_scoped_rows(
                order,
                key="arrivals",
                loose_rows=loose_arrivals,
                available_count=available_count,
            ),
            inbounds=order_scoped_rows(
                order,
                key="inbounds",
                loose_rows=loose_inbounds,
                available_count=available_count,
            ),
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )
        for index, order in enumerate(orders)
    ]

    shown_count = len(rows)
    subtitle = (
        f"共 {total_count} 张，显示前 {shown_count} 张；可继续按状态筛选，比如查看交付中订单。"
        if total_count > shown_count
        else f"共 {shown_count} 张"
    )
    return {
        "id": "procurement-order-list",
        "type": "procurement.order.list",
        "title": "采购订单",
        "subtitle": subtitle,
        "stats": [],
        "sections": [
            {
                "title": "订单列表",
                "columns": order_list_columns(
                    include_details=include_details,
                    include_delivery=include_delivery,
                    include_arrivals=include_arrivals,
                    include_inbounds=include_inbounds,
                ),
                "rows": rows,
                "total": total_count,
                "truncated": total_count > shown_count,
                "unit": "张",
            }
        ],
    }


def order_list_columns(
    *,
    include_details: bool,
    include_delivery: bool,
    include_arrivals: bool,
    include_inbounds: bool,
) -> list[dict[str, str]]:
    columns = [
        {"key": "orderNo", "label": "订单号"},
        {"key": "status", "label": "状态"},
        {"key": "supplier", "label": "供应商"},
        {"key": "requestNo", "label": "采购申请"},
    ]
    if include_details:
        columns.append({"key": "detailCount", "label": "明细"})
    if include_delivery:
        columns.append({"key": "delivery", "label": "送货"})
    if include_arrivals:
        columns.append({"key": "arrival", "label": "到货"})
    if include_inbounds:
        columns.append({"key": "inbound", "label": "入库"})
    return columns


def order_widget(
    *,
    order: dict[str, Any],
    index: int,
    delivery_plans: list[dict[str, Any]],
    arrivals: list[dict[str, Any]],
    inbounds: list[dict[str, Any]],
    include_details: bool,
    include_delivery: bool,
    include_arrivals: bool,
    include_inbounds: bool,
) -> dict[str, Any]:
    summary = order_summary(order, index)
    return {
        "id": f"procurement-order-{summary['orderNo']}",
        "type": "procurement.order.detail",
        "title": str(summary["orderNo"]),
        "subtitle": f"{summary['status']} · {summary['supplier']}",
        "badges": [summary["status"]],
        "stats": order_widget_stats(
            order=order,
            delivery_plans=delivery_plans,
            arrivals=arrivals,
            inbounds=inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        ),
        "sections": order_widget_sections(
            order=order,
            index=index,
            delivery_plans=delivery_plans,
            arrivals=arrivals,
            inbounds=inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        ),
    }


def order_scoped_rows(
    order: dict[str, Any],
    *,
    key: str,
    loose_rows: list[dict[str, Any]],
    available_count: int,
) -> list[dict[str, Any]]:
    rows = list_dicts(order.get(key))
    return rows or loose_rows if available_count == 1 else rows
