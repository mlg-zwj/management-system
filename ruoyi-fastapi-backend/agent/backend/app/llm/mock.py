"""未配置提供方时使用的确定性模拟 LLM 适配器。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from backend.app.core.logging import make_logger
from backend.app.llm.adapter import LLMAdapter, LLMRequest, LLMResponse, LLMUsage

if TYPE_CHECKING:
    from backend.app.services.ai_conversation_writer import AIConversationWriter

logger = make_logger("llm")


class MockLLM(LLMAdapter):
    """为开发和测试返回静态补全结果。"""

    def __init__(
        self,
        *,
        writer: AIConversationWriter | None = None,
        response: LLMResponse | None = None,
    ) -> None:
        self._writer = writer
        self._response = response

    async def complete(self, request: LLMRequest, *, trace_id: str | None = None) -> LLMResponse:
        response = self._response or LLMResponse(
            raw_output='{"message":"mock"}',
            parsed_text='{"message":"mock"}',
            tool_calls=[],
            finish_reason="stop",
            usage=LLMUsage(),
            model=request.model or "mock",
            model_version=request.model_version or "mock",
        )
        if request.tools and not response.tool_calls:
            response.error_class = response.error_class or "empty_tool_calls"
            response.error_message = response.error_message or "No tool calls returned by mock LLM."
            logger.warning(
                "llm_empty_tool_calls",
                error_code="LLM_TOOL_CALL_EMPTY",
                session_id=str(request.session_id),
                trace_id=trace_id,
            )
        if self._writer is not None:
            await self._writer.write(request, response, trace_id=trace_id)
        return response
