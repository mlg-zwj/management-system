"""Agent 会话消息与事件发布的可复用运行时工具。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from backend.app.events import EventBus, EventLayer, StandardEvent
from backend.app.services.session_state import SessionSnapshot, SessionStateService

UTC = timezone.utc


async def publish_event(
    event_bus: EventBus,
    event_type: str,
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    layer: EventLayer = "agent",
) -> None:
    await event_bus.publish(
        StandardEvent(
            type=event_type,
            layer=layer,
            trace_id=trace_id,
            session_id=str(snapshot.id),
            payload=payload,
        )
    )


async def append_message(
    session_state: SessionStateService,
    event_bus: EventBus,
    *,
    snapshot: SessionSnapshot,
    role: str,
    content: str,
    trace_id: str,
    event_type: str,
    message_id: str | None = None,
    created_at: str | None = None,
    attachments: list[Any] | None = None,
    reasoning_content: str | None = None,
    metrics: dict[str, Any] | None = None,
    ui_actions: list[dict[str, Any]] | None = None,
    interaction: dict[str, Any] | None = None,
    widgets: list[dict[str, Any]] | None = None,
) -> None:
    message = {
        "id": message_id or str(uuid4()),
        "role": role,
        "content": content,
        "created_at": created_at or datetime.now(UTC).isoformat(),
    }
    if reasoning_content:
        message["reasoningContent"] = reasoning_content
    if metrics:
        message["metrics"] = metrics
    if ui_actions:
        message["uiActions"] = ui_actions
    if interaction:
        message["interaction"] = interaction
    if widgets:
        message["widgets"] = widgets
    if attachments:
        message["attachments"] = [_attachment_payload(attachment) for attachment in attachments]

    messages = [*snapshot.state.get("messages", []), message]
    await session_state.patch_state(str(snapshot.id), {"messages": messages})
    await publish_event(
        event_bus,
        event_type,
        snapshot=snapshot,
        trace_id=trace_id,
        payload=message,
    )


def conversation_history(snapshot: SessionSnapshot, *, limit: int = 16) -> list[dict[str, Any]]:
    messages = snapshot.state.get("messages")
    if not isinstance(messages, list):
        return []
    history: list[dict[str, Any]] = []
    for message in messages[-limit:]:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = message.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            history.append({"role": role, "content": content})
    return history


def next_turn_id(snapshot: SessionSnapshot) -> int:
    messages = snapshot.state.get("messages")
    if not isinstance(messages, list):
        return 1
    return sum(
        1
        for message in messages
        if isinstance(message, dict) and message.get("role") == "user"
    )


def json_snapshot(value: Any) -> Any:
    seen: set[int] = set()

    def normalize(item: Any) -> Any:
        if item is None or isinstance(item, (str, int, float, bool)):
            return item
        if isinstance(item, datetime):
            return item.isoformat()
        if isinstance(item, UUID):
            return str(item)
        if isinstance(item, dict):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return {str(key): normalize(child) for key, child in item.items()}
            finally:
                seen.remove(object_id)
        if isinstance(item, (list, tuple, set)):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return [normalize(child) for child in item]
            finally:
                seen.remove(object_id)
        return str(item)

    return normalize(value)


def _attachment_payload(attachment: Any) -> dict[str, Any]:
    if hasattr(attachment, "model_dump"):
        return attachment.model_dump(exclude_none=True)
    if isinstance(attachment, dict):
        return {str(key): value for key, value in attachment.items() if value is not None}
    return {"value": str(attachment)}
