from __future__ import annotations

import asyncio
from uuid import uuid4

from backend.app.agent import session_runtime
from backend.app.services.session_state import SessionSnapshot


class _FakeSessionState:
    def __init__(self) -> None:
        self.patch_calls: list[tuple[str, dict]] = []

    async def patch_state(self, session_id: str, patch: dict) -> None:
        self.patch_calls.append((session_id, patch))


class _FakeEventBus:
    def __init__(self) -> None:
        self.events = []

    async def publish(self, event) -> None:
        self.events.append(event)


class _FakeAttachment:
    def model_dump(self, *, exclude_none: bool = False) -> dict:
        payload = {"file_id": "file-1", "relative_path": None}
        return {
            key: value
            for key, value in payload.items()
            if not exclude_none or value is not None
        }


def test_append_message_patches_state_and_publishes_event() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="会话",
        state={"messages": [{"role": "user", "content": "旧消息"}]},
    )
    session_state = _FakeSessionState()
    event_bus = _FakeEventBus()

    asyncio.run(
        session_runtime.append_message(
            session_state,
            event_bus,
            snapshot=snapshot,
            role="assistant",
            content="新消息",
            trace_id="trace-1",
            event_type="message.assistant.created",
            message_id="message-1",
            created_at="2026-06-19T00:00:00+00:00",
            attachments=[_FakeAttachment()],
            ui_actions=[{"type": "open"}],
        )
    )

    assert len(session_state.patch_calls) == 1
    patched_messages = session_state.patch_calls[0][1]["messages"]
    assert patched_messages[-1] == {
        "id": "message-1",
        "role": "assistant",
        "content": "新消息",
        "created_at": "2026-06-19T00:00:00+00:00",
        "uiActions": [{"type": "open"}],
        "attachments": [{"file_id": "file-1"}],
    }
    assert event_bus.events[0].type == "message.assistant.created"
    assert event_bus.events[0].trace_id == "trace-1"
    assert event_bus.events[0].session_id == str(snapshot.id)
    assert event_bus.events[0].payload == patched_messages[-1]


def test_conversation_history_filters_recent_user_and_assistant_messages() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="会话",
        state={
            "messages": [
                {"role": "tool", "content": "隐藏"},
                {"role": "user", "content": "  "},
                {"role": "user", "content": "你好"},
                {"role": "assistant", "content": "收到"},
            ]
        },
    )

    assert session_runtime.conversation_history(snapshot) == [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "收到"},
    ]
    assert session_runtime.next_turn_id(snapshot) == 2


def test_json_snapshot_normalizes_cycles() -> None:
    payload: dict[str, object] = {"requestId": 1}
    payload["self"] = payload

    assert session_runtime.json_snapshot(payload) == {
        "requestId": 1,
        "self": "[Circular]",
    }
