"""与提供方无关的 LLM 请求、响应、流式输出和适配器契约。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(slots=True)
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass(slots=True)
class LLMRequest:
    session_id: UUID
    user_id: UUID
    conversation_id: UUID
    turn_id: int
    system: str
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]] = field(default_factory=list)
    model: str | None = None
    model_version: str | None = None
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int = 2048
    seed: int | None = None
    tool_choice: str | dict[str, Any] | None = None


@dataclass(slots=True)
class LLMResponse:
    raw_output: str
    parsed_text: str | None
    tool_calls: list[dict[str, Any]]
    finish_reason: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    latency_ms: int = 0
    retry_count: int = 0
    fallback_triggered: bool = False
    error_class: str | None = None
    error_message: str | None = None
    model: str | None = None
    model_version: str | None = None


@dataclass(slots=True)
class LLMStreamChunk:
    delta: str = ""
    response: LLMResponse | None = None


class FallbackPolicy:
    """M2 hook for weak-model preprocessing fallback strategies."""

    async def maybe_adjust_request(self, request: LLMRequest) -> LLMRequest:
        return request


class LLMAdapter(ABC):
    """本地、模拟和远程 LLM 提供方共同实现的抽象接口。"""

    @abstractmethod
    async def complete(self, request: LLMRequest, *, trace_id: str | None = None) -> LLMResponse:
        raise NotImplementedError

    async def stream_complete(
        self,
        request: LLMRequest,
        *,
        trace_id: str | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        response = await self.complete(request, trace_id=trace_id)
        if response.parsed_text:
            yield LLMStreamChunk(delta=response.parsed_text)
        yield LLMStreamChunk(response=response)
