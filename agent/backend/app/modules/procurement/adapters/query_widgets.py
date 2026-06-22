"""采购查询 UI widget 入口。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_order_widgets import (
    order_list_widget,
    order_widget,
)
from backend.app.modules.procurement.adapters.query_widget_rules import (
    PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT,
    arrival_content_requested,
    delivery_content_requested,
    inbound_content_requested,
    is_supplier_query_result,
    query_detail_content_allowed,
    query_question,
)
from backend.app.modules.procurement.adapters.query_widget_utils import list_dicts


def query_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return []
    if is_supplier_query_result(result):
        return []

    orders = list_dicts(result.get("orders"))
    if not orders:
        return []

    loose_delivery_plans = list_dicts(result.get("deliveryPlans"))
    loose_arrivals = list_dicts(result.get("arrivals"))
    loose_inbounds = list_dicts(result.get("inbounds"))
    question = query_question(result)
    include_details = query_detail_content_allowed(result)
    include_delivery = delivery_content_requested(question)
    include_arrivals = arrival_content_requested(question)
    include_inbounds = inbound_content_requested(question)
    displayed_orders = orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]
    if include_details and len(displayed_orders) == 1:
        order = displayed_orders[0]
        return [
            order_widget(
                order=order,
                index=0,
                delivery_plans=list_dicts(order.get("deliveryPlans")) or loose_delivery_plans,
                arrivals=list_dicts(order.get("arrivals")) or loose_arrivals,
                inbounds=list_dicts(order.get("inbounds")) or loose_inbounds,
                include_details=include_details,
                include_delivery=include_delivery,
                include_arrivals=include_arrivals,
                include_inbounds=include_inbounds,
            )
        ]

    return [
        order_list_widget(
            orders=displayed_orders,
            available_count=len(orders),
            total=result.get("total"),
            loose_delivery_plans=loose_delivery_plans,
            loose_arrivals=loose_arrivals,
            loose_inbounds=loose_inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )
    ]
