"""采购员报价到达通知 payload 和文案。"""

from __future__ import annotations

from typing import Any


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
