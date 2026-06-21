from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from backend.app.config.settings import Settings
from backend.app.llm.adapter import LLMRequest
from backend.app.llm.deepseek import DeepSeekLLM


class _UsageTailDeepSeekLLM(DeepSeekLLM):
    async def _stream_chat_completion(
        self,
        request: LLMRequest,
        model: str,
    ) -> AsyncIterator[dict[str, Any]]:
        yield {
            "choices": [
                {
                    "delta": {"content": "hello"},
                    "finish_reason": None,
                }
            ]
        }
        yield {
            "choices": [],
            "usage": {
                "prompt_tokens": 2,
                "completion_tokens": 3,
                "total_tokens": 5,
            },
        }


def _settings() -> Settings:
    return Settings(
        DEEPSEEK_API_KEY="test-key",
        DEEPSEEK_CHAT_MODEL="test-model",
    )


def _request() -> LLMRequest:
    return LLMRequest(
        session_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        turn_id=1,
        system="You are a test assistant.",
        messages=[{"role": "user", "content": "hi"}],
    )


def test_deepseek_stream_ignores_usage_tail_with_empty_choices() -> None:
    async def run() -> list[Any]:
        llm = _UsageTailDeepSeekLLM(_settings())
        return [chunk async for chunk in llm.stream_complete(_request())]

    chunks = asyncio.run(run())

    assert chunks[0].delta == "hello"
    response = chunks[-1].response
    assert response is not None
    assert response.parsed_text == "hello"
    assert response.usage.prompt_tokens == 2
    assert response.usage.completion_tokens == 3
    assert response.usage.total_tokens == 5
    assert response.error_class is None
