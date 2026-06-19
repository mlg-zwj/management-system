"""供应商常驻会话的采购事件文案和主题。"""

from __future__ import annotations

from typing import Any


def supplier_received_message(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    priority_index = payload.get("supplierPriorityIndex") or assignment.get("priorityIndex")
    candidate_suppliers = payload.get("candidateSuppliers")
    candidate_count = len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0
    candidate_text = f"，候选供应商 {candidate_count} 家" if candidate_count else ""
    if payload.get("requiresPrice") is False:
        priority_text = f"，当前接单优先级第 {priority_index} 位" if priority_index else ""
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细"
            f"{candidate_text}{priority_text}。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细{candidate_text}。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )


def supplier_assignment_topic(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    if payload.get("requiresPrice") is False:
        return "award_received"
    return "supplier_inquiry_received"


def supplier_reply_message(assignment: dict[str, Any]) -> str:
    order_no = _order_no(assignment)
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    supplier_name = assignment.get("supplierName") or "当前供应商"
    if assignment.get("status") == "quoted":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return (
            f"{supplier_name} 已提交报价：{order_no}{price_text}，"
            "等待采购员截单或询价截止后统一比价。"
        )
    if assignment.get("status") == "submitted_to_erp":
        price = reply.get("finalConfirmedPrice")
        price_text = f"，报价：{price}" if price is not None else ""
        return f"{supplier_name} 已提交报价：{order_no}{price_text}，报价结果已提交 ERP 排序比价。"
    if assignment.get("status") == "accepted":
        delivery = reply.get("deliveryDate")
        if not delivery and reply.get("deliveryDays") is not None:
            delivery = f"{reply.get('deliveryDays')} 天"
        if not delivery:
            delivery = _first_text(
                payload,
                (
                    "deliveryDate",
                    "delivery_date",
                    "deliveryDueAt",
                    "delivery_due_at",
                    "expectedDate",
                    "expected_date",
                ),
            ) or _first_text(
                purchase_payload,
                (
                    "deliveryDate",
                    "delivery_date",
                    "deliveryDueAt",
                    "delivery_due_at",
                    "expectedDate",
                    "expected_date",
                ),
            )
        return f"{supplier_name} 已接单：{order_no}，预计交期：{delivery or '未填写'}。"
    if assignment.get("status") == "rejected":
        return f"{supplier_name} 已拒单：{order_no}。"
    return f"{supplier_name} 已拒单：{order_no}。"


def supplier_exception_message(assignment: dict[str, Any], exception: dict[str, Any]) -> str:
    reason = exception.get("reason") or exception.get("payload", {}).get("reason") or "未填写原因"
    supplier_name = assignment.get("supplierName") or "当前供应商"
    return f"{supplier_name} 已提交订单异常：{_order_no(assignment)}，原因：{reason}。"


def _order_no(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    return str(payload.get("orderNo") or purchase_order.get("orderNo") or "未返回单号")


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None
