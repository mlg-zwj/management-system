"""Agent 通用 LLM 聊天运行时。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from backend.app.llm import LLMAdapter, LLMRequest
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc


async def chat_with_llm(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    llm: LLMAdapter | None,
    assistant_only: Callable[..., Awaitable[Any]],
    publish: Callable[..., Awaitable[None]],
    get_session: Callable[[str], Awaitable[SessionSnapshot]],
    system_prompt: Callable[..., str],
    conversation_history: Callable[[SessionSnapshot], list[dict[str, Any]]],
    next_turn_id: Callable[[SessionSnapshot], int],
    actor_role: str | None = None,
) -> Any:
    if llm is None:
        return await assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="chat",
            assistant_message="我已收到。当前后端未配置真实 LLM，只能记录这轮对话。",
            status=str(snapshot.state.get("status") or "created"),
        )

    request = LLMRequest(
        session_id=snapshot.id,
        user_id=snapshot.user_id,
        conversation_id=snapshot.id,
        turn_id=next_turn_id(snapshot),
        system=system_prompt(snapshot, actor_role=actor_role),
        messages=conversation_history(snapshot),
        temperature=0.4,
        max_tokens=2048,
    )
    assistant_message_id = str(uuid4())
    assistant_created_at = datetime.now(UTC).isoformat()
    await publish(
        "message.assistant.started",
        snapshot=snapshot,
        trace_id=trace_id,
        layer="llm",
        payload={
            "id": assistant_message_id,
            "role": "assistant",
            "content": "",
            "created_at": assistant_created_at,
        },
    )
    reasoning_content = "正在处理你的请求，整理回复内容。\n"
    await publish(
        "message.assistant.reasoning_delta",
        snapshot=snapshot,
        trace_id=trace_id,
        layer="agent",
        payload={
            "id": assistant_message_id,
            "role": "assistant",
            "delta": reasoning_content,
        },
    )

    response = None
    content_parts: list[str] = []
    async for chunk in llm.stream_complete(request, trace_id=trace_id):
        if chunk.delta:
            content_parts.append(chunk.delta)
            await publish(
                "message.assistant.delta",
                snapshot=snapshot,
                trace_id=trace_id,
                layer="llm",
                payload={
                    "id": assistant_message_id,
                    "role": "assistant",
                    "delta": chunk.delta,
                    "content": "".join(content_parts),
                },
            )
        if chunk.response is not None:
            response = chunk.response

    assistant_message = ""
    if response is not None:
        assistant_message = (response.parsed_text or "").strip()
    if not assistant_message:
        assistant_message = "".join(content_parts).strip()
    if not assistant_message:
        error_message = "UNKNOWN_ERROR"
        if response is not None:
            error_message = response.error_message or response.error_class or "UNKNOWN_ERROR"
        assistant_message = f"LLM 调用失败：{error_message}"

    metrics_payload: dict[str, Any] | None = None
    if response is not None:
        metrics_payload = {
            "model": response.model or request.model,
            "modelVersion": response.model_version or request.model_version,
            "latencyMs": response.latency_ms,
            "promptTokens": response.usage.prompt_tokens,
            "completionTokens": response.usage.completion_tokens,
            "totalTokens": response.usage.total_tokens,
            "finishReason": response.finish_reason,
            "errorClass": response.error_class,
        }
        await publish(
            "message.assistant.metrics",
            snapshot=snapshot,
            trace_id=trace_id,
            layer="llm",
            payload={
                "id": assistant_message_id,
                **metrics_payload,
            },
        )

    reasoning_done_delta = "回复已生成。\n"
    final_reasoning_content = f"{reasoning_content}{reasoning_done_delta}"
    await publish(
        "message.assistant.reasoning_delta",
        snapshot=snapshot,
        trace_id=trace_id,
        layer="agent",
        payload={
            "id": assistant_message_id,
            "role": "assistant",
            "delta": reasoning_done_delta,
            "content": final_reasoning_content,
        },
    )
    await publish(
        "message.assistant.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        layer="llm",
        payload={
            "id": assistant_message_id,
            "role": "assistant",
            "content": assistant_message,
            "finish_reason": response.finish_reason if response else "unknown",
            "error_class": response.error_class if response else "unknown",
            "reasoningContent": final_reasoning_content,
            "reasoning_content": final_reasoning_content,
        },
    )

    return await assistant_only(
        snapshot=await get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="chat",
        assistant_message=assistant_message,
        status=str(snapshot.state.get("status") or "created"),
        message_id=assistant_message_id,
        created_at=assistant_created_at,
        reasoning_content=final_reasoning_content,
        metrics=metrics_payload,
    )
