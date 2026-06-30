"""ERP execution item mapping helpers for Agent procurement compatibility."""

from __future__ import annotations

from typing import Any, Callable


NonEmpty = Callable[[Any], str | None]
IntValue = Callable[[Any], int | None]
DisplayOrderNo = Callable[[dict[str, Any]], str]


def execution_item_dispatch_assignments(
    item: dict[str, Any],
    dispatches: list[dict[str, Any]],
    order_payload: dict[str, Any],
    *,
    non_empty: NonEmpty,
    int_value: IntValue,
    display_order_no: DisplayOrderNo,
) -> list[dict[str, Any]]:
    assignments: list[dict[str, Any]] = []
    for dispatch in dispatches:
        dispatch_id = non_empty(dispatch.get("id"))
        if not dispatch_id:
            continue
        reply = dispatch_reply_payload(dispatch)
        payload = {
            **order_payload,
            "dispatch": dispatch,
            "reply": reply,
            "dispatchId": dispatch.get("id"),
            "erpDispatchId": dispatch.get("id"),
            "supplierId": dispatch.get("supplierId"),
            "supplierName": dispatch.get("supplierName"),
            "requiresPrice": str(dispatch.get("stage") or "").lower() == "quote",
        }
        assignments.append(
            {
                "id": f"dispatch:{dispatch_id}",
                "purchaseOrderId": non_empty(item.get("itemKey")) or "erp:item",
                "supplierId": str(dispatch.get("supplierId") or ""),
                "supplierAuthUserId": None,
                "supplierCode": str(dispatch.get("supplierCode") or dispatch.get("supplierId") or ""),
                "supplierName": non_empty(dispatch.get("supplierName")) or "ERP supplier",
                "priorityIndex": int_value(dispatch.get("priorityIndex")),
                "status": legacy_dispatch_status(dispatch),
                "payload": payload,
                "reply": reply,
                "order": {"id": item.get("itemKey"), "orderNo": display_order_no(item), "payload": payload},
                "publishedAt": dispatch.get("publishedAt") or dispatch.get("createdAt"),
                "deadlineAt": dispatch.get("deadlineAt"),
                "submittedAt": dispatch.get("submittedToErpAt"),
                "repliedAt": dispatch.get("repliedAt"),
                "closedAt": dispatch.get("closedAt"),
                "closedReason": dispatch.get("closedReason"),
            }
        )
    return assignments


def unique_supplier_execution_assignments(assignments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}
    for assignment in assignments:
        key = supplier_execution_business_key(assignment)
        current = by_key.get(key)
        if current is None or supplier_execution_priority(assignment) > supplier_execution_priority(current):
            by_key[key] = assignment
    return list(by_key.values())


def supplier_execution_business_key(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    erp_item = payload.get("erpExecutionItem") if isinstance(payload.get("erpExecutionItem"), dict) else {}
    supplier = assignment.get("supplierId") or assignment.get("supplierCode") or assignment.get("supplierName")
    group_id = payload.get("groupId") or payload.get("splitGroupId") or erp_item.get("groupId")
    if group_id:
        return f"group:{supplier}:{group_id}"
    order_id = payload.get("orderId") or payload.get("erpOrderId") or erp_item.get("orderId")
    if order_id:
        return f"order:{supplier}:{order_id}"
    return f"item:{supplier}:{payload.get('requestNo') or erp_item.get('requestNo') or assignment.get('id')}"


def supplier_execution_priority(assignment: dict[str, Any]) -> int:
    assignment_id = str(assignment.get("id") or "").strip().lower()
    status = str(assignment.get("status") or "").strip().lower()
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    actions = {
        str(action).strip().lower()
        for action in payload.get("actions", [])
        if str(action).strip()
    } if isinstance(payload.get("actions"), list) else set()
    is_authoritative_order = assignment_id.startswith("order:")
    if is_authoritative_order and (
        "create_delivery" in actions
        or status in {"accepted", "exception_reported", "delivery_created", "shipping", "rejected"}
    ):
        return 60
    if is_authoritative_order and (
        "accept_order" in actions
        or "reject_order" in actions
        or status in {"pending_acceptance"}
    ):
        return 45
    if "create_delivery" in actions:
        return 50
    if status in {"accepted", "exception_reported", "delivery_created", "shipping"}:
        return 50
    if "accept_order" in actions or "reject_order" in actions:
        return 40
    if status in {"pending_acceptance"}:
        return 40
    if status in {"quoted", "submitted_to_erp"}:
        return 30
    if "submit_quote" in actions:
        return 20
    if status in {"quote_pending", "published"}:
        return 20
    return 10


def legacy_dispatch_status(dispatch: dict[str, Any]) -> str:
    status = str(dispatch.get("status") or "").strip().lower()
    if status in {"quote_replied", "quote_submitted", "quote_received"}:
        return "quoted"
    if status in {"quote_pending", "pending_quote"}:
        return "quote_pending"
    if status in {"accept_pending", "pending"}:
        return "pending_acceptance"
    if status == "accepted":
        return "accepted"
    if status == "rejected":
        return "rejected"
    return status or "published"


def dispatch_reply_payload(dispatch: dict[str, Any]) -> dict[str, Any] | None:
    reply = dispatch.get("reply") if isinstance(dispatch.get("reply"), dict) else None
    if reply is None:
        return None
    nested = reply.get("reply") if isinstance(reply.get("reply"), dict) else {}
    quote = reply.get("quote") if isinstance(reply.get("quote"), dict) else {}
    return {**reply, **quote, **nested}
