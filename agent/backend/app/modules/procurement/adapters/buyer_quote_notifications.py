"""采购员报价通知队列 payload 适配。"""

from __future__ import annotations

from typing import Any


def buyer_quote_notifications_from_order(order: dict[str, Any]) -> list[dict[str, Any]]:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    business_stage = order.get("businessStage") or payload.get("businessStage")
    if business_stage != "quote":
        return []
    quote_results = payload.get("quoteResults")
    if not isinstance(quote_results, list):
        return []
    assignments = order.get("assignments")
    assignment_items = assignments if isinstance(assignments, list) else []
    assignments_by_id = {
        str(item.get("id")): item
        for item in assignment_items
        if isinstance(item, dict) and item.get("id")
    }
    details = payload.get("details")
    candidate_suppliers = payload.get("candidateSuppliers")
    notifications = []
    for quote in quote_results:
        if not isinstance(quote, dict):
            continue
        order_supplier_id = str(quote.get("orderSupplierId") or "")
        if not order_supplier_id:
            continue
        assignment = assignments_by_id.get(order_supplier_id) or {}
        supplier_name = (
            quote.get("supplierName")
            or assignment.get("supplierName")
            or quote.get("supplierCode")
            or "供应商"
        )
        quoted_at = quote.get("quotedAt") or assignment.get("repliedAt")
        notifications.append(
            {
                "id": f"{order.get('id')}:{order_supplier_id}",
                "purchaseOrderId": order.get("id"),
                "orderSupplierId": order_supplier_id,
                "orderNo": payload.get("orderNo") or order.get("orderNo"),
                "requestNo": payload.get("requestNo") or order.get("requestNo"),
                "status": order.get("status"),
                "supplierCode": quote.get("supplierCode") or assignment.get("supplierCode"),
                "supplierName": supplier_name,
                "detailCount": len(details) if isinstance(details, list) else 0,
                "supplierCount": len(candidate_suppliers)
                if isinstance(candidate_suppliers, list)
                else len(assignments) if isinstance(assignments, list) else 0,
                "quoteCount": len([item for item in quote_results if isinstance(item, dict)]),
                "quotedAt": quoted_at,
                "quoteExpiresAt": order.get("quoteExpiresAt") or payload.get("quoteExpiresAt"),
                "quoteResult": quote,
                "order": order,
            }
        )
    return notifications


def is_actionable_buyer_quote_notification(notification: dict[str, Any]) -> bool:
    return str(notification.get("status") or "") in {
        "quote_collecting",
        "awaiting_backend_order",
        "quote_expired",
    }
