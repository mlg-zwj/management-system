"""委外只读查询、跟单和异常查询会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.modules.outsource.adapters import query_intent
from backend.app.modules.outsource.adapters import query_presentation
from backend.app.services.session_state import SessionSnapshot


@dataclass(slots=True)
class OutsourceQueryDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]
    run_followup_skill: Callable[..., dict[str, Any]]
    run_exception_skill: Callable[..., dict[str, Any]]


async def query_outsource_status(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    routed_query: str | None,
    deps: OutsourceQueryDependencies,
) -> Any:
    query = _query_text(content, routed_query)
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    await deps.publish(
        "workflow.outsource.query.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"query": query},
    )
    result = await asyncio.to_thread(
        deps.run_query_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        query=query,
        timeout=settings.llm_timeout_seconds,
    )
    context_patch = query_intent.outsource_query_context_patch(content, result)
    if context_patch:
        await deps.session_state.patch_state(str(snapshot.id), context_patch)
        snapshot = SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, **context_patch},
        )
    await deps.publish(
        "workflow.outsource.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    widgets = query_presentation.outsource_query_widgets(result)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"outsource.query.{result.get('intent') or 'read'}",
        assistant_message=query_presentation.outsource_query_message(
            result,
            structured=bool(widgets),
        ),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=query_presentation.outsource_query_ui_actions(result),
        widgets=widgets,
    )


async def run_outsource_followup(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    routed_query: str | None,
    deps: OutsourceQueryDependencies,
) -> Any:
    query = _query_text(content, routed_query)
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    await deps.publish(
        "workflow.outsource.followup.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"query": query},
    )
    result = await asyncio.to_thread(
        deps.run_followup_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        query=query,
        timeout=settings.llm_timeout_seconds,
    )
    await deps.publish(
        "workflow.outsource.followup.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    widgets = query_presentation.outsource_query_widgets(result)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"outsource.followup.{result.get('intent') or 'progress'}",
        assistant_message=query_presentation.outsource_followup_message(
            result,
            structured=bool(widgets),
        ),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=query_presentation.outsource_query_ui_actions(result),
        widgets=widgets,
    )


async def run_outsource_exception(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    routed_query: str | None,
    deps: OutsourceQueryDependencies,
) -> Any:
    query = _query_text(content, routed_query)
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    await deps.publish(
        "workflow.outsource.exception.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"query": query},
    )
    result = await asyncio.to_thread(
        deps.run_exception_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        query=query,
        timeout=settings.llm_timeout_seconds,
    )
    await deps.publish(
        "workflow.outsource.exception.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    widgets = query_presentation.outsource_query_widgets(result) if result.get("mode") == "list" else []
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"outsource.exception.{result.get('mode') or 'handle'}",
        assistant_message=query_presentation.outsource_exception_message(
            result,
            structured=bool(widgets),
        ),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=query_presentation.outsource_query_ui_actions(result) if widgets else [],
        widgets=widgets,
    )


def _query_text(content: str, routed_query: str | None) -> str:
    return (routed_query or "").strip() or query_intent.extract_outsource_query(content)
