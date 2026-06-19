"""采购查询结果的 assistant 文本格式化。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.query_message_parts import (
    compact_order_details,
    compact_status_errors,
    query_intro,
    query_scope_text,
)
from backend.app.modules.procurement.adapters.query_supplier_messages import supplier_query_message
from backend.app.modules.procurement.adapters.query_widget_rules import (
    arrival_content_requested,
    delivery_content_requested,
    inbound_content_requested,
    is_supplier_query_result,
    query_detail_content_allowed,
    query_question,
)
from backend.app.modules.procurement.adapters.query_widget_utils import (
    compact_status_rows,
    first_non_empty,
    list_dicts,
    purchase_order_status_text,
)


def query_message(result: dict[str, Any], *, structured: bool = False) -> str:
    if result.get("status") == "not_implemented":
        return str(
            result.get("message")
            or "采购查询接口尚未返回真实数据，请确认 ERP 查询接口已启用。"
        )
    query = str(result.get("query") or "").strip() or "最近记录"
    orders = list_dicts(result.get("orders"))
    dispatches = list_dicts(result.get("dispatches"))
    loose_delivery_plans = list_dicts(result.get("deliveryPlans"))
    loose_arrivals = list_dicts(result.get("arrivals"))
    loose_inbounds = list_dicts(result.get("inbounds"))
    errors = list_dicts(result.get("errors"))
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        message = str(result.get("message") or "采购查询失败。")
        if status == "erp_auth_error":
            return message
        if errors:
            message += f" 异常信息：{compact_status_errors(errors)}。"
        return message

    if is_supplier_query_result(result):
        return supplier_query_message(
            query=query,
            orders=orders,
            total=result.get("total"),
            errors=errors,
        )

    if (
        not orders
        and not dispatches
        and not loose_delivery_plans
        and not loose_arrivals
        and not loose_inbounds
    ):
        scope_text = query_scope_text(query, filters)
        message = f"没有查到{scope_text}相关的采购记录。"
        if errors:
            message += f" 部分接口返回异常：{compact_status_errors(errors)}"
        return message

    if any(list_dicts(order.get("deliveryPlans")) for order in orders):
        loose_delivery_plans = []
    if any(list_dicts(order.get("arrivals")) for order in orders):
        loose_arrivals = []
    if any(list_dicts(order.get("inbounds")) for order in orders):
        loose_inbounds = []

    question = query_question(result)
    include_details = query_detail_content_allowed(result)
    include_delivery = delivery_content_requested(question)
    include_arrivals = arrival_content_requested(question)
    include_inbounds = inbound_content_requested(question)

    if structured:
        return query_structured_message(
            query=query,
            filters=filters,
            orders=orders,
            dispatches=dispatches,
            loose_delivery_plans=loose_delivery_plans,
            loose_arrivals=loose_arrivals,
            loose_inbounds=loose_inbounds,
            total=result.get("total"),
            errors=errors,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )

    lines = [query_intro(query, filters, orders, dispatches, result.get("total"))]
    if orders:
        for order in orders[:5]:
            order_no = first_non_empty(order, "orderNo", "purchaseOrderNo") or "未返回订单号"
            status_text = purchase_order_status_text(first_non_empty(order, "status", "orderStatus"))
            partner = first_non_empty(order, "partnerName", "supplierName") or "未返回供应商"
            request_no = first_non_empty(order, "requestNo")
            order_parts = [f"- {order_no}：{status_text}", f"供应商 {partner}"]
            if request_no not in (None, ""):
                order_parts.append(f"采购申请 {request_no}")
            lines.append("；".join(order_parts) + "。")
            details = list_dicts(order.get("details"))
            if details:
                lines.append(compact_order_details(details))
            delivery_plans = list_dicts(order.get("deliveryPlans"))
            if delivery_plans:
                lines.append(f"  送货：{compact_status_rows(delivery_plans)}。")
            arrivals = list_dicts(order.get("arrivals"))
            if arrivals:
                lines.append(f"  到货：{compact_status_rows(arrivals)}。")
            inbounds = list_dicts(order.get("inbounds"))
            if inbounds:
                lines.append(f"  入库：{compact_status_rows(inbounds)}。")
    if dispatches:
        lines.append("供应商协同任务：")
        for dispatch in dispatches[:5]:
            source_no = (
                first_non_empty(dispatch, "sourceNo", "orderNo", "purchaseOrderNo")
                or "未返回来源单号"
            )
            supplier = first_non_empty(dispatch, "supplierName", "partnerName") or "未返回供应商"
            stage = first_non_empty(dispatch, "stage", "sourceType") or "未返回阶段"
            task_status = first_non_empty(dispatch, "status", "replyStatus") or "未返回"
            lines.append(f"- {source_no}：供应商 {supplier}；阶段 {stage}；状态 {task_status}。")
    if loose_delivery_plans:
        lines.append(f"送货记录：{compact_status_rows(loose_delivery_plans)}。")
    if loose_arrivals:
        lines.append(f"到货记录：{compact_status_rows(loose_arrivals)}。")
    if loose_inbounds:
        lines.append(f"入库记录：{compact_status_rows(loose_inbounds)}。")
    if errors:
        lines.append(f"部分接口返回异常：{compact_status_errors(errors)}。")
    return "\n".join(lines)

def query_structured_message(
    *,
    query: str,
    filters: dict[str, Any],
    orders: list[dict[str, Any]],
    dispatches: list[dict[str, Any]],
    loose_delivery_plans: list[dict[str, Any]],
    loose_arrivals: list[dict[str, Any]],
    loose_inbounds: list[dict[str, Any]],
    total: Any,
    errors: list[dict[str, Any]],
    include_details: bool,
    include_delivery: bool,
    include_arrivals: bool,
    include_inbounds: bool,
) -> str:
    lines = [query_intro(query, filters, orders, dispatches, total)]
    if orders:
        first_order = orders[0]
        order_no = first_non_empty(first_order, "orderNo", "purchaseOrderNo")
        status_text = purchase_order_status_text(first_non_empty(first_order, "status", "orderStatus"))
        partner = first_non_empty(first_order, "partnerName", "supplierName")
        if len(orders) == 1 and order_no:
            summary_parts = [f"{order_no}：{status_text}"]
            if partner:
                summary_parts.append(f"供应商 {partner}")
            request_no = first_non_empty(first_order, "requestNo")
            if request_no:
                summary_parts.append(f"采购申请 {request_no}")
            lines.append("；".join(summary_parts) + "。")

        facts = []
        detail_count = sum(len(list_dicts(order.get("details"))) for order in orders)
        if include_details and detail_count:
            facts.append(f"明细共 {detail_count} 项")
        delivery_count = sum(len(list_dicts(order.get("deliveryPlans"))) for order in orders) + len(
            loose_delivery_plans
        )
        if include_delivery and delivery_count:
            facts.append(f"送货记录 {delivery_count} 条")
        arrival_count = sum(len(list_dicts(order.get("arrivals"))) for order in orders) + len(
            loose_arrivals
        )
        if include_arrivals and arrival_count:
            facts.append(f"到货记录 {arrival_count} 条")
        inbound_count = sum(len(list_dicts(order.get("inbounds"))) for order in orders) + len(
            loose_inbounds
        )
        if include_inbounds and inbound_count:
            facts.append(f"入库记录 {inbound_count} 条")
        if facts:
            lines.append("已整理：" + "；".join(facts) + "。")
            lines.append("详情已放到下方订单卡片，便于查看对应业务进度。")
        else:
            lines.append("订单基础信息已放到下方订单表。")
    elif dispatches:
        lines.append("供应商协同任务已整理为下方业务卡片。")
    if errors:
        lines.append(f"部分接口返回异常：{compact_status_errors(errors)}。")
    return "\n".join(lines)
