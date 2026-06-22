"""支持流式输出的 DeepSeek 聊天补全适配器。"""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

import httpx

from backend.app.config.settings import Settings
from backend.app.core.logging import make_logger
from backend.app.llm.adapter import (
    FallbackPolicy,
    LLMAdapter,
    LLMRequest,
    LLMResponse,
    LLMStreamChunk,
    LLMUsage,
)

if TYPE_CHECKING:
    from backend.app.services.ai_conversation_writer import AIConversationWriter

logger = make_logger("llm")


class DeepSeekLLM(LLMAdapter):
    """调用 DeepSeek 兼容 HTTP API，并标准化响应。"""

    def __init__(
        self,
        settings: Settings,
        *,
        writer: AIConversationWriter | None = None,
        fallback_policy: FallbackPolicy | None = None,
        timeout_seconds: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._writer = writer
        self._fallback_policy = fallback_policy or FallbackPolicy()
        self._timeout_seconds = timeout_seconds or settings.llm_timeout_seconds
        self._transport = transport

    async def complete(self, request: LLMRequest, *, trace_id: str | None = None) -> LLMResponse:
        adjusted_request = await self._fallback_policy.maybe_adjust_request(request)
        started_at = time.perf_counter()
        model = adjusted_request.model or self._settings.deepseek_chat_model

        if not self._settings.deepseek_api_key:
            response = self._error_response(
                adjusted_request,
                model,
                "llm_api_error",
                "DEEPSEEK_API_KEY is not configured.",
            )
        else:
            try:
                raw = await self._post_chat_completion(adjusted_request, model)
                response = self._parse_response(raw, adjusted_request, model)
            except httpx.TimeoutException as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "timeout",
                    f"DeepSeek timeout: {exc}",
                )
            except httpx.HTTPStatusError as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "llm_api_error",
                    f"DeepSeek API error: HTTP {exc.response.status_code} {exc.response.text}",
                )
            except httpx.HTTPError as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "llm_api_error",
                    f"DeepSeek API error: {exc}",
                )
            except (KeyError, TypeError, ValueError) as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "schema_invalid",
                    f"DeepSeek response schema invalid: {exc}",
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

    async def stream_complete(
        self,
        request: LLMRequest,
        *,
        trace_id: str | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        adjusted_request = await self._fallback_policy.maybe_adjust_request(request)
        started_at = time.perf_counter()
        model = adjusted_request.model or self._settings.deepseek_chat_model

        if not self._settings.deepseek_api_key:
            response = self._error_response(
                adjusted_request,
                model,
                "llm_api_error",
                "DEEPSEEK_API_KEY is not configured.",
            )
        else:
            raw_events: list[dict[str, Any]] = []
            content_parts: list[str] = []
            tool_calls: list[dict[str, Any]] = []
            usage_payload: dict[str, Any] = {}
            finish_reason = "unknown"
            try:
                async for raw in self._stream_chat_completion(adjusted_request, model):
                    raw_events.append(raw)
                    usage = raw.get("usage") or {}
                    if isinstance(usage, dict) and usage:
                        usage_payload = usage
                    choices = raw.get("choices") or []
                    if not choices:
                        continue
                    choice = choices[0]
                    delta = choice.get("delta") or {}
                    content_delta = delta.get("content")
                    if isinstance(content_delta, str) and content_delta:
                        content_parts.append(content_delta)
                        yield LLMStreamChunk(delta=content_delta)
                    delta_tool_calls = delta.get("tool_calls") or []
                    if isinstance(delta_tool_calls, list):
                        tool_calls.extend(delta_tool_calls)
                    if choice.get("finish_reason"):
                        finish_reason = str(choice["finish_reason"])
                raw_output = "\n".join(
                    json.dumps(item, ensure_ascii=False) for item in raw_events
                )
                response = LLMResponse(
                    raw_output=raw_output,
                    parsed_text="".join(content_parts),
                    tool_calls=tool_calls,
                    finish_reason=finish_reason,
                    usage=LLMUsage(
                        prompt_tokens=int(usage_payload.get("prompt_tokens") or 0),
                        completion_tokens=int(usage_payload.get("completion_tokens") or 0),
                        total_tokens=int(usage_payload.get("total_tokens") or 0),
                    ),
                    model=model,
                    model_version=adjusted_request.model_version or model,
                )
            except httpx.TimeoutException as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "timeout",
                    f"DeepSeek timeout: {exc}",
                )
            except httpx.HTTPStatusError as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "llm_api_error",
                    f"DeepSeek API error: HTTP {exc.response.status_code} {exc.response.text}",
                )
            except httpx.HTTPError as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "llm_api_error",
                    f"DeepSeek API error: {exc}",
                )
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                response = self._error_response(
                    adjusted_request,
                    model,
                    "schema_invalid",
                    f"DeepSeek response schema invalid: {exc}",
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

        yield LLMStreamChunk(response=response)

    async def _post_chat_completion(self, request: LLMRequest, model: str) -> dict[str, Any]:
        payload = self._chat_payload(request, model, stream=False)

        async with httpx.AsyncClient(
            timeout=self._timeout_seconds,
            transport=self._transport,
        ) as client:
            response = await client.post(
                f"{self._settings.deepseek_base_url.rstrip('/')}/chat/completions",
                headers=self._headers(),
                json={key: value for key, value in payload.items() if value is not None},
            )
            response.raise_for_status()
            return response.json()

    async def _stream_chat_completion(
        self,
        request: LLMRequest,
        model: str,
    ) -> AsyncIterator[dict[str, Any]]:
        payload = self._chat_payload(request, model, stream=True)

        async with httpx.AsyncClient(
            timeout=self._timeout_seconds,
            transport=self._transport,
        ) as client:
            async with client.stream(
                "POST",
                f"{self._settings.deepseek_base_url.rstrip('/')}/chat/completions",
                headers=self._headers(),
                json={key: value for key, value in payload.items() if value is not None},
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if not data or data == "[DONE]":
                        if data == "[DONE]":
                            break
                        continue
                    yield json.loads(data)

    def _chat_payload(self, request: LLMRequest, model: str, *, stream: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": request.system}, *request.messages],
            "temperature": request.temperature,
            "top_p": request.top_p,
            "max_tokens": request.max_tokens,
            "stream": stream,
        }
        if request.tools:
            payload["tools"] = request.tools
        if request.tool_choice:
            payload["tool_choice"] = request.tool_choice

        thinking = self._settings.deepseek_thinking.strip().lower()
        if thinking == "enabled":
            payload["thinking"] = {"type": thinking}
            if self._settings.deepseek_reasoning_effort:
                payload["reasoning_effort"] = self._settings.deepseek_reasoning_effort

        return payload

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._settings.deepseek_api_key}",
            "Content-Type": "application/json",
        }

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
            raw_output=json.dumps(raw, ensure_ascii=False),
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
