"""排产只读查询和预排产查询会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.app.modules.scheduling.adapters import query_intent
from backend.app.modules.scheduling.adapters import query_presentation
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc


@dataclass(slots=True)
class SchedulingQueryDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]
    infer_query_intent: Callable[[str], str]
    scheduling_context: Callable[[SessionSnapshot], dict[str, Any]]


async def query_scheduling_status(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    routed_query: str | None,
    routed_payload: dict[str, Any] | None,
    deps: SchedulingQueryDependencies,
) -> Any:
    structured_payload = routed_payload if isinstance(routed_payload, dict) else {}
    raw_filters = structured_payload.get("filters")
    structured_filters = raw_filters if isinstance(raw_filters, dict) else {}
    structured_filters = scheduling_filters_from_state(
        snapshot,
        intent=str(structured_payload.get("intent") or ""),
        filters=structured_filters,
    )
    query = (routed_query or "").strip()
    intent = str(structured_payload.get("intent") or "") or deps.infer_query_intent(content)
    context = deps.scheduling_context(snapshot)
    text_filters = query_intent.scheduling_filters_from_text(content, context=context)
    structured_filters = {**text_filters, **structured_filters}
    if intent == "preplan_result" and not str(structured_filters.get("preplanSessionId") or "").strip():
        preplan = snapshot.state.get("scheduling_preplan")
        if isinstance(preplan, dict):
            session_id = str(
                preplan.get("sessionId")
                or preplan.get("preplanSessionId")
                or ""
            ).strip()
            if session_id:
                structured_filters = {**structured_filters, "preplanSessionId": session_id}
    mold = str(structured_filters.get("mold") or "").strip().upper()
    part = str(structured_filters.get("part") or "").strip().upper()
    if mold and part:
        structured_filters = {
            **structured_filters,
            "mold": mold,
            "part": query_intent.scheduling_part_item(mold, part),
        }
    elif mold:
        structured_filters = {**structured_filters, "mold": mold}
    if intent == "part_operations" and not str(structured_filters.get("part") or "").strip():
        requested_order = str(structured_filters.get("order") or "").strip()
        order_match = query_intent.SCHEDULING_ORDER_CODE_RE.search(content)
        if order_match and not requested_order:
            requested_order = order_match.group(0).upper()
            structured_filters = {**structured_filters, "order": requested_order}
        last_order = str(context.get("lastOrder") or "").strip()
        last_part = str(context.get("lastPart") or "").strip()
        if last_part and (not requested_order or not last_order or requested_order == last_order):
            structured_filters = {**structured_filters, "part": last_part}
        if not requested_order and not str(structured_filters.get("part") or "").strip() and mold:
            pending_context = {
                **context,
                "pendingIntent": "part_operations",
                "lastMold": mold,
                "updatedAt": datetime.now(UTC).isoformat(),
            }
            await deps.session_state.patch_state(str(snapshot.id), {"scheduling_context": pending_context})
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.query.missing_part",
                assistant_message=(
                    f"要查模具 {mold} 的未排产工序，还需要零件号。"
                    "请回复零件号，例如 UB-07；也可以直接说：模具号 M250238-P4，零件号 UB-07，查询未排产工序。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        structured_payload = {**structured_payload, "intent": intent, "filters": structured_filters}
    settings = deps.get_settings()
    await deps.publish(
        "workflow.scheduling.query.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"query": query, "payload": structured_payload},
    )
    workflow_token = deps.procurement_token(bearer_token, settings.scheduling_api_token)
    result = await asyncio.to_thread(
        deps.run_query_skill,
        base_url=settings.scheduling_base_url.strip(),
        token=workflow_token,
        question=content,
        query=query,
        intent=intent or None,
        filters=structured_filters,
        timeout=settings.scheduling_timeout_seconds,
        write_timeout=(
            getattr(settings, "scheduling_write_timeout_seconds", settings.scheduling_timeout_seconds)
            if intent == "preplan_preview"
            else settings.scheduling_timeout_seconds
        ),
    )
    context_patch = scheduling_query_context_patch(result)
    if context_patch:
        await deps.session_state.patch_state(str(snapshot.id), context_patch)
        snapshot = SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, **context_patch},
        )
    await deps.publish(
        "workflow.scheduling.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    widgets = query_presentation.scheduling_query_widgets(result)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"scheduling.query.{result.get('intent') or 'read'}",
        assistant_message=query_presentation.scheduling_query_message(
            result,
            structured=bool(widgets),
        ),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=query_presentation.scheduling_query_ui_actions(result),
        interaction=query_presentation.scheduling_query_interaction(result),
        widgets=widgets,
    )


def scheduling_filters_from_state(
    snapshot: SessionSnapshot,
    *,
    intent: str,
    filters: dict[str, Any],
) -> dict[str, Any]:
    next_filters = dict(filters)
    if intent == "preplan_result" and not (
        next_filters.get("preplanSessionId") or next_filters.get("session_id")
    ):
        preplan = snapshot.state.get("scheduling_preplan")
        if isinstance(preplan, dict):
            session_id = preplan.get("sessionId") or preplan.get("session_id")
            if session_id:
                next_filters["preplanSessionId"] = str(session_id)
    if intent == "outsource_suggestions" and not (
        next_filters.get("preplanSessionId") or next_filters.get("session_id")
    ):
        preplan = snapshot.state.get("scheduling_preplan")
        if isinstance(preplan, dict):
            session_id = preplan.get("sessionId") or preplan.get("session_id")
            if session_id:
                next_filters["preplanSessionId"] = str(session_id)
    if intent == "preplan_preview" and not next_filters.get("order"):
        context = snapshot.state.get("scheduling_context")
        if isinstance(context, dict) and context.get("lastOrder"):
            next_filters["order"] = context.get("lastOrder")
    return next_filters


def scheduling_query_context_patch(result: dict[str, Any]) -> dict[str, Any]:
    if str(result.get("status") or "") not in {"ok", "partial"}:
        return {}
    intent = str(result.get("intent") or "")
    if intent in {"preplan_preview", "preplan_result"}:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        session = result.get("session") if isinstance(result.get("session"), dict) else {}
        rows = _list_dicts(result.get("rows"))
        if not rows:
            rows = _list_dicts(result.get("tasks"))
        outsource_suggestions = _list_dicts(result.get("outsourceSuggestions"))
        machine_assignments = _list_dicts(result.get("machineAssignments"))
        session_id = (
            result.get("preplanSessionId")
            or result.get("sessionId")
            or _first_non_empty(session, "session_id", "sessionId", "session_code", "id")
        )
        summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
        if not summary and isinstance(result.get("riskSummary"), dict):
            summary = result.get("riskSummary") or {}
        first_resource = (
            _first_non_empty(rows[0], "resource", "machine", "resource_id", "workcenter")
            if rows
            else None
        )
        if not first_resource and outsource_suggestions:
            first_resource = _first_non_empty(
                outsource_suggestions[0],
                "resource",
                "machine",
                "resource_id",
                "workcenter",
            )
        if not first_resource and machine_assignments:
            first_resource = _first_non_empty(
                machine_assignments[0],
                "resource",
                "machine",
                "resource_id",
                "workcenter",
            )
        return {
            "scheduling_context": {
                **scheduling_context_from_result_filters(filters),
                "lastIntent": intent,
                "lastMachine": filters.get("machine") or filters.get("resource") or first_resource,
                "updatedAt": datetime.now(UTC).isoformat(),
            },
            "scheduling_preplan": {
                "sessionId": session_id,
                "order": filters.get("order")
                or _first_non_empty(session, "order", "order_name", "gongdan_id"),
                "part": filters.get("part")
                or _first_non_empty(session, "part", "item", "item_id", "part_code"),
                "mold": filters.get("mold")
                or _first_non_empty(session, "mold", "mold_code"),
                "resource": filters.get("machine") or filters.get("resource") or first_resource,
                "summary": summary,
                "tasks": rows[:50],
                "outsourceSuggestions": outsource_suggestions[:50],
                "machineAssignments": machine_assignments[:50],
                "updatedAt": datetime.now(UTC).isoformat(),
            },
        }
    rows = _list_dicts(result.get("rows"))
    if not rows:
        return {}
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    first = rows[0]
    return {
        "scheduling_context": {
            "lastIntent": result.get("intent"),
            "lastOrder": filters.get("order") or _first_non_empty(first, "name", "gongdan_id", "order"),
            "lastPart": filters.get("part") or _first_non_empty(first, "item_id", "name", "part_code"),
            "lastMold": filters.get("mold") or _first_non_empty(first, "mold_code", "mold"),
            "lastMachine": filters.get("machine") or _first_non_empty(first, "resource", "machine"),
            "pendingIntent": "",
            "updatedAt": datetime.now(UTC).isoformat(),
        }
    }


def scheduling_context_from_result_filters(filters: dict[str, Any]) -> dict[str, Any]:
    return {
        "lastOrder": filters.get("order") or "",
        "lastPart": filters.get("part") or "",
        "lastMold": filters.get("mold") or "",
        "lastMachine": filters.get("machine") or "",
        "pendingIntent": "",
    }


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
