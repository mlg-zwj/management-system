"""本地 Qwen 兼容聊天补全适配器。"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import httpx

from backend.app.config.settings import Settings
from backend.app.core.logging import make_logger
from backend.app.llm.adapter import (
    FallbackPolicy,
    LLMAdapter,
    LLMRequest,
    LLMResponse,
    LLMUsage,
)

if TYPE_CHECKING:
    from backend.app.services.ai_conversation_writer import AIConversationWriter

logger = make_logger("llm")


class LocalQwenLLM(LLMAdapter):
    """调用本地托管的 OpenAI 兼容 Qwen 接口。"""

    def __init__(
        self,
        settings: Settings,
        *,
        writer: AIConversationWriter | None = None,
        fallback_policy: FallbackPolicy | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        self._settings = settings
        self._writer = writer
        self._fallback_policy = fallback_policy or FallbackPolicy()
        self._timeout_seconds = timeout_seconds

    async def complete(self, request: LLMRequest, *, trace_id: str | None = None) -> LLMResponse:
        adjusted_request = await self._fallback_policy.maybe_adjust_request(request)
        started_at = time.perf_counter()
        model = adjusted_request.model or self._settings.local_qwen_model

        try:
            raw = await self._post_chat_completion(adjusted_request, model)
            response = self._parse_response(raw, adjusted_request, model)
        except httpx.TimeoutException as exc:
            response = self._error_response(
                adjusted_request,
                model,
                "timeout",
                f"LLM timeout: {exc}",
            )
        except httpx.HTTPError as exc:
            response = self._error_response(
                adjusted_request,
                model,
                "llm_api_error",
                f"LLM API error: {exc}",
            )
        except (KeyError, TypeError, ValueError) as exc:
            response = self._error_response(
                adjusted_request,
                model,
                "schema_invalid",
                f"LLM response schema invalid: {exc}",
            )

        response.latency_ms = int((time.perf_counter() - started_at) * 1000)
        if adjusted_request.tools and not response.tool_calls and response.error_class is None:
            response.error_class = "empty_tool_calls"
            response.error_message = "Model returned no tool calls while tools were offered."
            logger.warning(
                "llm_empty_tool_calls",
                error_code="LLM_TOOL_CALL_EMPTY",
                session_id=str(adjusted_request.session_id),
                trace_id=trace_id,
            )

        if self._writer is not None:
            await self._writer.write(adjusted_request, response, trace_id=trace_id)

        return response

    async def _post_chat_completion(self, request: LLMRequest, model: str) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": request.system}, *request.messages],
            "temperature": request.temperature,
            "top_p": request.top_p,
            "max_tokens": request.max_tokens,
        }
        if request.tools:
            payload["tools"] = request.tools
        if request.tool_choice:
            payload["tool_choice"] = request.tool_choice
        if request.seed is not None:
            payload["seed"] = request.seed

        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            response = await client.post(
                f"{self._settings.local_qwen_base_url.rstrip('/')}/chat/completions",
                json={key: value for key, value in payload.items() if value is not None},
            )
            response.raise_for_status()
            return response.json()

    def _parse_response(
        self,
        raw: dict[str, Any],
        request: LLMRequest,
        model: str,
    ) -> LLMResponse:
        choice = raw["choices"][0]
        message = choice.get("message", {})
        content = message.get("content")
        tool_calls = message.get("tool_calls") or []
        usage = raw.get("usage") or {}
        return LLMResponse(
            raw_output=str(raw),
            parsed_text=content,
            tool_calls=tool_calls,
            finish_reason=choice.get("finish_reason") or "unknown",
            usage=LLMUsage(
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                total_tokens=int(usage.get("total_tokens") or 0),
            ),
            model=model,
            model_version=request.model_version or model,
        )

    def _error_response(
        self,
        request: LLMRequest,
        model: str,
        error_class: str,
        error_message: str,
    ) -> LLMResponse:
        logger.error(
            "llm_complete_failed",
            error_code=f"LLM_{error_class.upper()}",
            session_id=str(request.session_id),
            error_class=error_class,
        )
        return LLMResponse(
            raw_output="",
            parsed_text=None,
            tool_calls=[],
            finish_reason="error",
            error_class=error_class,
            error_message=error_message,
            model=model,
            model_version=request.model_version or model,
        )
