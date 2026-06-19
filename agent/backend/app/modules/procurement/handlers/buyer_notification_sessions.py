"""采购侧供应商订单通知的会话写入和未读状态。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from backend.app.agent.role_profiles import role_state_payload
from backend.app.events import StandardEvent
from backend.app.modules.procurement.adapters.buyer_supplier_order_notification_payloads import (
    buyer_supplier_order_session_summary,
)


async def buyer_notification_target_user_ids(
    *,
    session_state: Any,
    buyer_user_id: Any,
) -> list[UUID]:
    target_user_ids: list[UUID] = []
    if buyer_user_id and str(buyer_user_id) != "00000000-0000-0000-0000-000000000000":
        try:
            buyer_user = await session_state.ensure_auth_user_identity(UUID(str(buyer_user_id)))
            target_user_ids.append(buyer_user.id)
        except ValueError:
            pass
    role_owner = await session_state.ensure_role_resident_identity("purchase_user")
    if role_owner.id not in target_user_ids:
        target_user_ids.append(role_owner.id)
    return target_user_ids


async def notify_buyer_supplier_order_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    assignment: dict[str, Any],
    notification: dict[str, Any],
    message_content: str,
) -> None:
    try:
        order_session = await session_state.ensure_buyer_supplier_order_session(
            user_id=user_id,
            assignment=assignment,
            extra_state=role_state_payload("purchase_user"),
        )
    except ValueError:
        return

    state = dict(order_session.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_order_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id") or uuid4())
    already_recorded = any(str(item.get("id")) == notification_id for item in current_notifications)
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": message_content,
        "buyerSupplierOrderNotificationId": notification_id,
        "created_at": notification.get("eventAt") or datetime.now(timezone.utc).isoformat(),
    }
    next_messages = messages if already_recorded else [*messages, message]
    updated = await session_state.patch_state(
        order_session.id,
        {
            "status": "buyer_supplier_order_active",
            "supplierOrder": assignment,
            "buyer_supplier_order_notifications": next_notifications[:100],
            "messages": next_messages[-100:],
            "unread": True,
        },
    )
    if not already_recorded:
        await event_store.publish(
            StandardEvent(
                type="message.assistant.created",
                layer="agent",
                session_id=str(updated.id),
                payload=message,
            )
        )

    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.supplier_order_session.updated",
            layer="agent",
            session_id=str(resident.id),
            payload={
                "session": buyer_supplier_order_session_summary(updated, notification),
                "notification": notification,
            },
        )
    )


async def notify_buyer_quote_received_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    notification: dict[str, Any],
    message_content: str,
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item for item in state.get("buyer_quote_notifications", []) if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": message_content,
        "buyerQuoteNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_quote_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.quote_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )


async def notify_buyer_supplier_reply_received_for_user(
    *,
    session_state: Any,
    event_store: Any,
    user_id: UUID,
    notification: dict[str, Any],
    message_content: str,
) -> None:
    resident = await session_state.ensure_buyer_resident_session(user_id=user_id)
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("buyer_supplier_reply_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification.get("id"))
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": message_content,
        "buyerSupplierReplyNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "buyer_resident_active",
            "buyer_supplier_reply_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.supplier_reply_received",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )
