"""Utilities for system-initiated role conversations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from backend.app.agent.role_profiles import (
    AgentRoleProfile,
    role_profile_for_key,
    role_profile_payload,
    role_state_payload,
)
from backend.app.events import StandardEvent

if TYPE_CHECKING:
    from backend.app.services import EventStore, SessionSnapshot, SessionStateService

ROLE_MESSAGE_LIMIT = 100
ROLE_NOTIFICATION_LIMIT = 100


async def ensure_role_proactive_session(
    *,
    session_state: SessionStateService,
    role_key: str,
    target_auth_user_id: UUID | None = None,
    title: str | None = None,
) -> SessionSnapshot:
    """Return the resident session that should receive a proactive role message."""

    profile = _require_role_profile(role_key)
    role_title = title or profile.title
    if profile.key == "supplier":
        if target_auth_user_id is None:
            raise ValueError("供应商主动消息必须指定 targetAuthUserId。")
        user = await session_state.ensure_auth_user_identity(target_auth_user_id)
        return await session_state.ensure_supplier_resident_session(user_id=user.id)

    owner = await session_state.ensure_role_resident_identity(profile.key)
    return await session_state.ensure_role_resident_session(
        role_key=profile.key,
        user_id=owner.id,
        title=role_title,
        welcome=f"这里是 {role_title}。系统会在这里持续发送相关任务和协同提醒。",
        extra_state={
            "roleResidentLabel": profile.label,
            "roleResidentTitle": role_title,
            **role_state_payload(profile.key, source="system_proactive"),
        },
    )


async def append_role_proactive_message(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    snapshot: SessionSnapshot,
    role_key: str,
    topic: str,
    content: str,
    payload: dict[str, Any] | None = None,
    state_patch: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> SessionSnapshot:
    """Append a system message and publish the unified proactive role event."""

    profile = _require_role_profile(role_key)
    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": content,
        "topic": topic,
        "roleProfileKey": profile.key,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    notification = {
        "id": message["id"],
        "topic": topic,
        "content": content,
        "roleProfileKey": profile.key,
        "payload": payload or {},
        "created_at": message["created_at"],
    }
    messages = [
        item
        for item in snapshot.state.get("messages", [])
        if isinstance(item, dict)
    ]
    messages.append(message)
    notifications = [
        item
        for item in snapshot.state.get("role_notifications", [])
        if isinstance(item, dict)
    ]
    notifications.append(notification)
    patch = {
        **role_state_payload(profile.key, source="system_proactive"),
        **(state_patch or {}),
        "messages": messages[-ROLE_MESSAGE_LIMIT:],
        "role_notifications": notifications[-ROLE_NOTIFICATION_LIMIT:],
    }
    updated = await session_state.patch_state(snapshot.id, patch)
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(snapshot.id),
            trace_id=trace_id,
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.role.proactive_message_created",
            layer="agent",
            session_id=str(snapshot.id),
            trace_id=trace_id,
            payload={
                "topic": topic,
                "roleProfile": role_profile_payload(profile),
                "payload": payload or {},
                "message": message,
                "notification": notification,
            },
        )
    )
    return updated


def _require_role_profile(role_key: str) -> AgentRoleProfile:
    profile = role_profile_for_key(role_key)
    if profile is None:
        raise ValueError(f"未知角色模板：{role_key}")
    return profile
