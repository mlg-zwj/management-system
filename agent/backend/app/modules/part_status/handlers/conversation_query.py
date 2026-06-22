"""零件状态查询会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.app.modules.part_status.adapters import query_intent
from backend.app.modules.part_status.adapters import query_presentation
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc


@dataclass(slots=True)
class PartStatusConversationQueryDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]


async def handle_part_status_query(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    payload: dict[str, Any],
    deps: PartStatusConversationQueryDependencies,
) -> Any:
    payload = query_intent.payload_from_context(snapshot, content, payload)
    mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
    part_no = str(payload.get("partNo") or payload.get("part_no") or "").strip()
    project_no = str(payload.get("projectNo") or payload.get("project_no") or "").strip()
    incomplete = query_intent.incomplete_code_parts(content, mold_no, part_no)
    if incomplete:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="part_status.query.incomplete_code",
            assistant_message=query_presentation.incomplete_code_message(incomplete),
            status=str(snapshot.state.get("status") or "created"),
        )

    missing = []
    if not mold_no:
        missing.append("moldNo")
    if not part_no:
        missing.append("partNo")
    if missing:
        part_candidates = query_intent.extract_part_candidates(content)
        if missing == ["partNo"] and len(part_candidates) > 1:
            candidate_text = "、".join(part_candidates)
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="part_status.query.ambiguous_partNo",
                assistant_message=(
                    f"识别到多个可能的零件号：{candidate_text}，请确认要查询哪一个零件号。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        context = {
            **query_intent.context(snapshot),
            "lastIntent": "part_status_query",
            "pendingQuery": {
                "type": "part_status_query",
                "moldNo": mold_no,
                "partNo": part_no,
                "projectNo": project_no,
                "missing": missing,
            },
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        snapshot = await patch_part_status_query_context(snapshot, context, deps=deps)
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"part_status.query.missing_{'_'.join(missing)}",
            assistant_message=query_presentation.missing_message(mold_no, part_no, missing),
            status=str(snapshot.state.get("status") or "created"),
        )

    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    await deps.publish(
        "workflow.part_status.query.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "moldNo": mold_no,
            "partNo": part_no,
            "projectNo": project_no,
        },
    )
    result = await asyncio.to_thread(
        deps.run_query_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        mold_no=mold_no,
        part_no=part_no,
        project_no=project_no,
        timeout=settings.llm_timeout_seconds,
    )
    await deps.publish(
        "workflow.part_status.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    if str(result.get("status") or "ok") in {"ok", "partial"}:
        query = result.get("query") if isinstance(result.get("query"), dict) else {}
        next_context = {
            **query_intent.context(snapshot),
            "lastIntent": "part_status_query",
            "lastMoldNo": str(query.get("moldNo") or mold_no),
            "lastPartNo": str(query.get("partNo") or part_no),
            "lastProjectNo": str(query.get("projectNo") or project_no),
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        next_context.pop("pendingQuery", None)
        snapshot = await patch_part_status_query_context(snapshot, next_context, deps=deps)

    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"part_status.query.{result.get('status') or 'ok'}",
        assistant_message=query_presentation.query_message(result),
        status=str(snapshot.state.get("status") or "created"),
    )


async def patch_part_status_query_context(
    snapshot: SessionSnapshot,
    context: dict[str, Any],
    *,
    deps: PartStatusConversationQueryDependencies,
) -> SessionSnapshot:
    patched_snapshot = await deps.session_state.patch_state(
        str(snapshot.id),
        {query_intent.PART_STATUS_CONTEXT_STATE_KEY: context},
    )
    if isinstance(patched_snapshot, SessionSnapshot):
        return patched_snapshot
    return SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={**snapshot.state, query_intent.PART_STATUS_CONTEXT_STATE_KEY: context},
    )
