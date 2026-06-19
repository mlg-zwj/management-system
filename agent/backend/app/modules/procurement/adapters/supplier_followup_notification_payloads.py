"""供应商跟单通知的会话 state patch 和消息记录构造。"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

ORDER_SUPPLIER_ID_KEYS = (
    "agentOrderSupplierId",
    "agent_order_supplier_id",
    "projectionOrderSupplierId",
    "projection_order_supplier_id",
    "orderSupplierId",
    "order_supplier_id",
)


def followup_order_supplier_id(action_payload: dict[str, Any]) -> str | None:
    return first_text(action_payload, ORDER_SUPPLIER_ID_KEYS)


def followup_message_record(
    *,
    assignment_id: str,
    action_payload: dict[str, Any],
    idempotency_key: str,
    content: str,
    event_at: str,
) -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "role": "assistant",
        "content": content,
        "supplierOrderId": assignment_id,
        "followupIdempotencyKey": idempotency_key or None,
        "followupRequest": action_payload,
        "created_at": event_at,
    }


def has_followup_message(messages: list[dict[str, Any]], idempotency_key: str) -> bool:
    return bool(
        idempotency_key
        and any(
            str(item.get("followupIdempotencyKey") or "") == idempotency_key
            for item in messages
        )
    )


def resident_followup_projection(
    *,
    state: dict[str, Any],
    assignment: dict[str, Any],
    message: dict[str, Any],
    already_recorded: bool,
    order_session_summary: dict[str, Any] | None,
) -> dict[str, Any]:
    assignment_id = str(assignment.get("id") or "")
    current_orders = list_dicts(state.get("supplier_orders"))
    next_orders = [
        item for item in current_orders if str(item.get("id") or "") != assignment_id
    ]
    next_orders.insert(0, assignment)

    current_messages = list_dicts(state.get("messages"))
    next_messages = current_messages if already_recorded else [*current_messages, message]
    current_linked_sessions = list_dicts(state.get("supplier_order_sessions"))
    next_linked_sessions = current_linked_sessions
    if order_session_summary is not None:
        next_linked_sessions = [
            item
            for item in current_linked_sessions
            if str(item.get("sessionId") or "") != str(order_session_summary.get("sessionId") or "")
        ]
        next_linked_sessions.insert(0, order_session_summary)
    return {
        "supplier_orders": next_orders[:50],
        "supplier_order_sessions": next_linked_sessions[:50],
        "messages": next_messages[-80:],
        "unread": True,
    }


def order_followup_projection(
    *,
    state: dict[str, Any],
    assignment: dict[str, Any],
    message: dict[str, Any],
    already_recorded: bool,
) -> dict[str, Any]:
    current_messages = list_dicts(state.get("messages"))
    next_messages = current_messages if already_recorded else [*current_messages, message]
    return {
        "status": "supplier_order_followup_active",
        "supplier_order": assignment,
        "supplierOrder": assignment,
        "messages": next_messages[-100:],
        "unread": True,
    }


def first_text(source: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            text = str(value).strip()
            if text:
                return text
    return None


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
