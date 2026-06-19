"""采购侧供应商事件通知的纯 payload 和展示文案构造。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def buyer_supplier_order_session_summary(
    snapshot: Any,
    notification: dict[str, Any],
) -> dict[str, Any]:
    return {
        "sessionId": str(snapshot.id),
        "title": snapshot.title or "供应商订单跟单",
        "roleResidentKey": "purchase_user",
        "conversationKind": "supplier_order",
        "hasUnread": True,
        "updatedAt": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
        "orderSupplierId": notification.get("orderSupplierId"),
        "purchaseOrderId": notification.get("purchaseOrderId"),
        "orderNo": notification.get("orderNo"),
        "supplierCode": notification.get("supplierCode"),
        "supplierName": notification.get("supplierName"),
    }


def buyer_quote_notification(assignment: dict[str, Any]) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    details = purchase_payload.get("details")
    candidate_suppliers = purchase_payload.get("candidateSuppliers")
    quote_results = purchase_payload.get("quoteResults")
    quote_result = None
    if isinstance(quote_results, list):
        for item in quote_results:
            if (
                isinstance(item, dict)
                and str(item.get("orderSupplierId")) == str(assignment.get("id"))
            ):
                quote_result = item
                break
    if quote_result is None:
        quote_result = {
            "orderSupplierId": assignment.get("id"),
            "supplierCode": assignment.get("supplierCode"),
            "supplierName": assignment.get("supplierName"),
            "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
            "linePrices": reply.get("linePrices")
            if isinstance(reply.get("linePrices"), list)
            else [],
            "deliveryDate": reply.get("deliveryDate"),
            "deliveryDays": reply.get("deliveryDays"),
            "remark": reply.get("remark"),
            "quotedAt": assignment.get("repliedAt"),
        }
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    quoted_at = quote_result.get("quotedAt") or assignment.get("repliedAt")
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": purchase_order.get("status"),
        "supplierCode": quote_result.get("supplierCode") or assignment.get("supplierCode"),
        "supplierName": (
            quote_result.get("supplierName") or assignment.get("supplierName") or "供应商"
        ),
        "detailCount": len(details) if isinstance(details, list) else 0,
        "supplierCount": len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0,
        "quoteCount": len([item for item in quote_results if isinstance(item, dict)])
        if isinstance(quote_results, list)
        else 1,
        "quotedAt": quoted_at,
        "quoteExpiresAt": purchase_order.get("quoteExpiresAt")
        or purchase_payload.get("quoteExpiresAt"),
        "quoteResult": quote_result,
        "order": purchase_order,
    }


def buyer_quote_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    detail_count = notification.get("detailCount") or 0
    quoted_at = notification.get("quotedAt") or "未返回时间"
    return (
        f"{supplier_name} 已提交报价：{order_no}，"
        f"共 {detail_count} 条明细，提交时间 {quoted_at}。"
    )


def buyer_supplier_reply_notification(
    assignment: dict[str, Any],
    *,
    exception: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    reply = assignment.get("reply") if isinstance(assignment.get("reply"), dict) else {}
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None

    status = str(assignment.get("status") or "")
    notification_kind = "exception" if exception is not None else "reply"
    event_at = (
        (exception or {}).get("createdAt")
        or (exception or {}).get("reportedAt")
        or assignment.get("repliedAt")
        or datetime.now(timezone.utc).isoformat()
    )
    delivery_date = _first_text(reply, ("deliveryDate", "delivery_date", "expectedDate"))
    if status == "accepted" and not delivery_date:
        delivery_date = _first_text(
            purchase_payload,
            (
                "deliveryDate",
                "delivery_date",
                "deliveryDueAt",
                "delivery_due_at",
                "expectedDate",
                "expected_date",
                "requiredDeliveryDate",
                "required_delivery_date",
                "delivery_deadline",
            ),
        )
    deadline_date = _first_text(
        reply,
        ("deadlineDate", "requiredDeliveryDate", "deliveryDeadline"),
    ) or _first_text(
        purchase_payload,
        (
            "deliveryDate",
            "delivery_date",
            "requiredDeliveryDate",
            "required_delivery_date",
            "delivery_deadline",
            "deadlineAt",
            "deadline_at",
        ),
    )
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:{notification_kind}:{status}:{event_at}",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": purchase_payload.get("orderNo") or purchase_order.get("orderNo"),
        "requestNo": purchase_payload.get("requestNo") or purchase_order.get("requestNo"),
        "status": status,
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "deliveryDate": delivery_date,
        "deliveryDays": reply.get("deliveryDays"),
        "deadlineDate": deadline_date,
        "onTime": _is_reply_on_time(delivery_date, deadline_date),
        "reply": reply,
        "exception": exception,
        "repliedAt": assignment.get("repliedAt"),
        "eventAt": event_at,
        "order": purchase_order,
    }


def buyer_supplier_reply_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    status = notification.get("status")
    exception = (
        notification.get("exception") if isinstance(notification.get("exception"), dict) else None
    )
    if exception is not None or status == "exception_reported":
        reason = _first_text(exception or {}, ("reason", "message", "remark")) or "未填写原因"
        requested = _first_text(
            exception or {},
            ("requestedDeliveryDate", "requested_delivery_date", "expectedDeliveryDate"),
        )
        requested_text = f"，建议交期：{requested}" if requested else ""
        return f"{supplier_name} 已反馈交付异常：{order_no}，原因：{reason}{requested_text}。"
    if status == "accepted":
        delivery = notification.get("deliveryDate")
        if not delivery and notification.get("deliveryDays") is not None:
            delivery = f"{notification.get('deliveryDays')} 天"
        deadline = notification.get("deadlineDate")
        deadline_text = f"，订单交期：{deadline}" if deadline else ""
        on_time = notification.get("onTime")
        if on_time is True:
            conclusion = "可按期交付"
        elif on_time is False:
            conclusion = "晚于订单交期"
        else:
            conclusion = "已确认可交付"
        return (
            f"{supplier_name} 已回复跟单：{order_no}，预计交期：{delivery or '未填写'}"
            f"{deadline_text}，{conclusion}。"
        )
    if status == "rejected":
        return f"{supplier_name} 已回复跟单：{order_no}，不能按当前订单交付。"
    return f"{supplier_name} 已回复跟单：{order_no}，状态：{status or '未返回'}。"


def buyer_supplier_order_published_notification(
    assignment: dict[str, Any],
) -> dict[str, Any] | None:
    purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    purchase_payload = (
        purchase_order.get("payload") if isinstance(purchase_order.get("payload"), dict) else {}
    )
    assignment_payload = (
        assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    )
    purchase_order_id = purchase_order.get("id") or assignment.get("purchaseOrderId")
    order_supplier_id = assignment.get("id")
    if not purchase_order_id or not order_supplier_id:
        return None
    event_at = assignment.get("publishedAt") or datetime.now(timezone.utc).isoformat()
    return {
        "id": f"{purchase_order_id}:{order_supplier_id}:published",
        "kind": "published",
        "buyerUserId": purchase_order.get("buyerUserId"),
        "purchaseOrderId": purchase_order_id,
        "orderSupplierId": order_supplier_id,
        "orderNo": (
            assignment_payload.get("orderNo")
            or purchase_payload.get("orderNo")
            or purchase_order.get("orderNo")
        ),
        "requestNo": (
            assignment_payload.get("requestNo")
            or purchase_payload.get("requestNo")
            or purchase_order.get("requestNo")
        ),
        "status": assignment.get("status"),
        "supplierCode": assignment.get("supplierCode"),
        "supplierName": assignment.get("supplierName") or "供应商",
        "eventAt": event_at,
        "order": purchase_order,
    }


def buyer_supplier_order_published_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    return (
        f"已创建 {supplier_name} 的订单跟单会话：{order_no}。"
        "供应商已收到接单信息，当前等待供应商接单回复。"
    )


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None


def _is_reply_on_time(delivery_date: str | None, deadline_date: str | None) -> bool | None:
    delivery = _date_prefix(delivery_date)
    deadline = _date_prefix(deadline_date)
    if delivery is None or deadline is None:
        return None
    return delivery <= deadline


def _date_prefix(value: str | None) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    if len(raw) < 10:
        return None
    candidate = raw[:10]
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate
