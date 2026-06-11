"""AI 提供方请求/响应记录的持久化辅助函数。"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AIConversation
from backend.app.llm.adapter import LLMRequest, LLMResponse


def serialize_tool_choice(tool_choice: str | dict[str, Any] | None) -> str | None:
    if tool_choice is None or isinstance(tool_choice, str):
        return tool_choice
    return json.dumps(tool_choice, ensure_ascii=False, separators=(",", ":"))


def build_ai_conversation_row(
    request: LLMRequest,
    response: LLMResponse,
    *,
    trace_id: str | None = None,
) -> dict[str, Any]:
    model = response.model or request.model or "unknown"
    model_version = response.model_version or request.model_version or model
    return {
        "conversation_id": request.conversation_id,
        "turn_id": request.turn_id,
        "llm_call_id": uuid4(),
        "session_id": request.session_id,
        "user_id": request.user_id,
        "trace_id": trace_id,
        "model": model,
        "model_version": model_version,
        "temperature": request.temperature,
        "top_p": request.top_p,
        "max_tokens": request.max_tokens,
        "seed": request.seed,
        "system_prompt": request.system,
        "messages": request.messages,
        "tools_offered": request.tools,
        "tool_choice": serialize_tool_choice(request.tool_choice),
        "raw_output": response.raw_output,
        "parsed_text": response.parsed_text,
        "tool_calls": response.tool_calls,
        "finish_reason": response.finish_reason,
        "latency_ms": response.latency_ms,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
        "retry_count": response.retry_count,
        "fallback_triggered": response.fallback_triggered,
        "error_class": response.error_class,
        "error_message": response.error_message,
    }


class AIConversationWriter:
    """将标准化 LLM 会话遥测记录写入数据库。"""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def write(
        self,
        request: LLMRequest,
        response: LLMResponse,
        *,
        trace_id: str | None = None,
    ) -> AIConversation:
        row = AIConversation(**build_ai_conversation_row(request, response, trace_id=trace_id))
        async with self._session_factory() as session:
            session.add(row)
            await session.commit()
            await session.refresh(row)
        return row
