"""采购订单查询 widget 构造。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_widget_utils import (
    compact_status_rows,
    detail_widget_row,
    first_non_empty,
    list_dicts,
    purchase_order_status_text,
    status_widget_row,
)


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

    rows = [
        order_list_widget_row(
            order=order,
            index=index,
            delivery_plans=(
                list_dicts(order.get("deliveryPlans")) or loose_delivery_plans
                if available_count == 1
                else list_dicts(order.get("deliveryPlans"))
            ),
            arrivals=(
                list_dicts(order.get("arrivals")) or loose_arrivals
                if available_count == 1
                else list_dicts(order.get("arrivals"))
            ),
            inbounds=(
                list_dicts(order.get("inbounds")) or loose_inbounds
                if available_count == 1
                else list_dicts(order.get("inbounds"))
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
                "columns": columns,
                "rows": rows,
                "total": total_count,
                "truncated": total_count > shown_count,
                "unit": "张",
            }
        ],
    }


def order_list_widget_row(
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
    order_no = first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
    row = {
        "orderNo": order_no,
        "status": purchase_order_status_text(first_non_empty(order, "status", "orderStatus")),
        "supplier": first_non_empty(order, "partnerName", "supplierName") or "未返回供应商",
        "requestNo": first_non_empty(order, "requestNo") or "-",
    }
    if include_details:
        row["detailCount"] = len(list_dicts(order.get("details")))
    if include_delivery:
        row["delivery"] = compact_status_rows(delivery_plans) if delivery_plans else "-"
    if include_arrivals:
        row["arrival"] = compact_status_rows(arrivals) if arrivals else "-"
    if include_inbounds:
        row["inbound"] = compact_status_rows(inbounds) if inbounds else "-"
    return row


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
    order_no = first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
    status_text = purchase_order_status_text(first_non_empty(order, "status", "orderStatus"))
    partner = first_non_empty(order, "partnerName", "supplierName") or "未返回供应商"
    request_no = first_non_empty(order, "requestNo")
    details = list_dicts(order.get("details"))

    sections: list[dict[str, Any]] = [
        {
            "title": "订单概览",
            "columns": [
                {"key": "orderNo", "label": "订单号"},
                {"key": "status", "label": "状态"},
                {"key": "supplier", "label": "供应商"},
                {"key": "requestNo", "label": "采购申请"},
            ],
            "rows": [
                {
                    "orderNo": order_no,
                    "status": status_text,
                    "supplier": partner,
                    "requestNo": request_no or "-",
                }
            ],
        }
    ]
    if include_details and details:
        sections.append(
            {
                "title": f"订单明细（{len(details)}项）",
                "columns": [
                    {"key": "name", "label": "名称"},
                    {"key": "specification", "label": "规格"},
                    {"key": "quantity", "label": "数量"},
                    {"key": "materialNo", "label": "物料号"},
                ],
                "rows": [detail_widget_row(detail) for detail in details[:12]],
                "total": len(details),
                "truncated": len(details) > 12,
            }
        )
    _append_status_section(
        sections,
        title="送货记录",
        rows=delivery_plans,
        include=include_delivery,
        no_label="送货单",
        no_keys=("deliveryNo", "deliveryPlanNo", "orderNo", "id"),
        status_keys=("status", "planStatus", "deliveryStatus"),
    )
    _append_status_section(
        sections,
        title="到货记录",
        rows=arrivals,
        include=include_arrivals,
        no_label="到货单",
        no_keys=("arrivalNo", "deliveryNo", "orderNo", "id"),
        status_keys=("status", "arrivalStatus"),
    )
    _append_status_section(
        sections,
        title="入库记录",
        rows=inbounds,
        include=include_inbounds,
        no_label="入库单",
        no_keys=("inboundNo", "orderNo", "id"),
        status_keys=("status", "inboundStatus"),
    )

    return {
        "id": f"procurement-order-{order_no}",
        "type": "procurement.order.detail",
        "title": str(order_no),
        "subtitle": f"{status_text} · {partner}",
        "badges": [status_text],
        "stats": order_widget_stats(
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
            details=details,
            delivery_plans=delivery_plans,
            arrivals=arrivals,
            inbounds=inbounds,
        ),
        "sections": sections,
    }


def order_widget_stats(
    *,
    include_details: bool,
    include_delivery: bool,
    include_arrivals: bool,
    include_inbounds: bool,
    details: list[dict[str, Any]],
    delivery_plans: list[dict[str, Any]],
    arrivals: list[dict[str, Any]],
    inbounds: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    stats = []
    if include_details:
        stats.append({"label": "明细", "value": len(details)})
    if include_delivery:
        stats.append({"label": "送货", "value": len(delivery_plans)})
    if include_arrivals:
        stats.append({"label": "到货", "value": len(arrivals)})
    if include_inbounds:
        stats.append({"label": "入库", "value": len(inbounds)})
    return stats


def _append_status_section(
    sections: list[dict[str, Any]],
    *,
    title: str,
    rows: list[dict[str, Any]],
    include: bool,
    no_label: str,
    no_keys: tuple[str, ...],
    status_keys: tuple[str, ...],
) -> None:
    if not include or not rows:
        return
    sections.append(
        {
            "title": f"{title}（{len(rows)}条）",
            "columns": [
                {"key": "no", "label": no_label},
                {"key": "status", "label": "状态"},
                {"key": "quantity", "label": "数量"},
            ],
            "rows": [
                status_widget_row(row, no_keys=no_keys, status_keys=status_keys)
                for row in rows[:8]
            ],
            "total": len(rows),
            "truncated": len(rows) > 8,
        }
    )
