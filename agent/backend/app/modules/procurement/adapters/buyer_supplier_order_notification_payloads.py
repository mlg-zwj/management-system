"""采购员供应商订单会话通知 payload。"""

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
