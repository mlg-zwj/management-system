from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import uuid4

from backend.app.agent import chat_runtime
from backend.app.llm import LLMAdapter, LLMRequest, LLMResponse, LLMStreamChunk, LLMUsage
from backend.app.services.session_state import SessionSnapshot


class _StreamingLLM(LLMAdapter):
    async def complete(self, request: LLMRequest, *, trace_id: str | None = None) -> LLMResponse:
        del request, trace_id
        raise AssertionError("stream_complete should be used")

    async def stream_complete(
        self,
        request: LLMRequest,
        *,
        trace_id: str | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        assert request.turn_id == 1
        assert request.system == "system:buyer"
        assert request.messages == [{"role": "user", "content": "你好"}]
        assert trace_id == "trace-1"
        yield LLMStreamChunk(delta="你好")
        yield LLMStreamChunk(delta="，已收到")
        yield LLMStreamChunk(
            response=LLMResponse(
                raw_output="raw",
                parsed_text="最终回复",
                tool_calls=[],
                finish_reason="stop",
                usage=LLMUsage(prompt_tokens=3, completion_tokens=4, total_tokens=7),
                latency_ms=12,
                model="mock-model",
                model_version="v1",
            )
        )


def _snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={
            "status": "created",
            "messages": [{"role": "user", "content": "你好"}],
        },
    )


def _run(awaitable):
    return asyncio.run(awaitable)


def test_chat_with_llm_returns_plain_message_when_llm_missing() -> None:
    snapshot = _snapshot()
    assistant_calls: list[dict] = []

    async def assistant_only(**kwargs):
        assistant_calls.append(kwargs)
        return kwargs

    async def publish(*args, **kwargs) -> None:
        raise AssertionError("missing llm path should not publish streaming events")

    result = _run(
        chat_runtime.chat_with_llm(
            snapshot=snapshot,
            trace_id="trace-1",
            llm=None,
            assistant_only=assistant_only,
            publish=publish,
            get_session=lambda _session_id: _async_value(snapshot),
            system_prompt=lambda _snapshot, actor_role=None: "",
            conversation_history=lambda _snapshot: [],
            next_turn_id=lambda _snapshot: 1,
        )
    )

    assert result["decision"] == "chat"
    assert "未配置真实 LLM" in result["assistant_message"]
    assert assistant_calls == [result]


def test_chat_with_llm_publishes_stream_events_and_metrics() -> None:
    snapshot = _snapshot()
    events: list[dict] = []
    assistant_calls: list[dict] = []

    async def assistant_only(**kwargs):
        assistant_calls.append(kwargs)
        return kwargs

    async def publish(event_type: str, **kwargs) -> None:
        events.append({"type": event_type, **kwargs})

    result = _run(
        chat_runtime.chat_with_llm(
            snapshot=snapshot,
            trace_id="trace-1",
            llm=_StreamingLLM(),
            actor_role="buyer",
            assistant_only=assistant_only,
            publish=publish,
            get_session=lambda _session_id: _async_value(snapshot),
            system_prompt=lambda _snapshot, actor_role=None: f"system:{actor_role}",
            conversation_history=lambda _snapshot: [{"role": "user", "content": "你好"}],
            next_turn_id=lambda _snapshot: 1,
        )
    )

    assert result["assistant_message"] == "最终回复"
    assert result["metrics"]["totalTokens"] == 7
    assert result["reasoning_content"] == "正在处理你的请求，整理回复内容。\n回复已生成。\n"
    assert [event["type"] for event in events] == [
        "message.assistant.started",
        "message.assistant.reasoning_delta",
        "message.assistant.delta",
        "message.assistant.delta",
        "message.assistant.metrics",
        "message.assistant.reasoning_delta",
        "message.assistant.completed",
    ]
    assert events[4]["payload"]["model"] == "mock-model"
    assert events[-1]["payload"]["content"] == "最终回复"
    assert assistant_calls == [result]


async def _async_value(value):
    return value
