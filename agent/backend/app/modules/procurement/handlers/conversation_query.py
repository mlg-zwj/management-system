"""采购查询会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.services.session_state import SessionSnapshot


@dataclass(slots=True)
class ProcurementConversationQueryDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]
    extract_procurement_query: Callable[[str], str]
    procurement_detail_query_missing_explicit_order_no: Callable[[str, str], bool]
    resolve_procurement_followup_query: Callable[[SessionSnapshot, str, str], str]
    procurement_query_context_patch: Callable[[dict[str, Any]], dict[str, Any]]
    procurement_query_widgets: Callable[[dict[str, Any]], list[dict[str, Any]]]
    procurement_query_message: Callable[..., str]
    procurement_query_ui_actions: Callable[[dict[str, Any]], list[dict[str, Any]]]
    should_query_procurement_trace: Callable[[str, dict[str, Any] | None], bool]
    procurement_trace_query_text: Callable[..., str]
    procurement_trace_access_context: Callable[..., Any]
    list_procurement_traces: Callable[..., Awaitable[list[Any]]]
    procurement_trace_query_message: Callable[..., str]


async def handle_procurement_query(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    actor_role: str | None,
    active_role_key: str | None,
    routed_query: str | None,
    routed_payload: dict[str, Any] | None,
    deps: ProcurementConversationQueryDependencies,
) -> Any:
    structured_payload = routed_payload if isinstance(routed_payload, dict) else {}
    structured_filters = structured_payload.get("filters")
    structured_filters = structured_filters if isinstance(structured_filters, dict) else {}
    has_structured_order_filter = any(
        str(structured_filters.get(key) or "").strip() for key in ("orderNo", "order_no")
    )
    query = (routed_query or "").strip() or deps.extract_procurement_query(content)
    if (
        deps.procurement_detail_query_missing_explicit_order_no(content, query)
        and not has_structured_order_filter
    ):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.query.missing_order_no",
            assistant_message=(
                "查询订单明细需要在消息里带上具体采购订单号，例如："
                "PO20260606002 订单明细。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    if deps.should_query_procurement_trace(content, structured_payload):
        trace_query = deps.procurement_trace_query_text(
            content=content,
            routed_query=query,
            filters=structured_filters,
        )
        access = deps.procurement_trace_access_context(
            active_role_key=active_role_key,
            actor_role=actor_role,
        )
        await deps.publish(
            "workflow.procurement.trace_query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": trace_query, "roleKey": active_role_key or actor_role},
        )
        traces = await deps.list_procurement_traces(
            access=access,
            query=trace_query or None,
            role_key=active_role_key or actor_role,
            limit=20 if trace_query else 6,
        )
        await deps.publish(
            "workflow.procurement.trace_query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": trace_query, "count": len(traces)},
        )
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.trace_query",
            assistant_message=deps.procurement_trace_query_message(
                traces=traces,
                query=trace_query,
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    settings = deps.get_settings()
    query = deps.resolve_procurement_followup_query(snapshot, content, query)
    await deps.publish(
        "workflow.procurement.query.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"query": query},
    )
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    result = await asyncio.to_thread(
        deps.run_query_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        query=query,
        intent=str(structured_payload.get("intent") or "") or None,
        filters=structured_filters,
        timeout=settings.llm_timeout_seconds,
    )
    if actor_role:
        result["viewerRole"] = actor_role.strip().lower()

    context_patch = deps.procurement_query_context_patch(result)
    if context_patch:
        await deps.session_state.patch_state(str(snapshot.id), context_patch)
        snapshot = SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, **context_patch},
        )
    await deps.publish(
        "workflow.procurement.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    widgets = deps.procurement_query_widgets(result)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="procurement.query",
        assistant_message=deps.procurement_query_message(result, structured=bool(widgets)),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=deps.procurement_query_ui_actions(result),
        widgets=widgets,
    )
