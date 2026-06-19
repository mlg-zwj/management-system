"""账户权限查询和确认写入会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.app.modules.account.adapters import permission_apply
from backend.app.modules.account.adapters import permission_payloads
from backend.app.modules.account.adapters import permission_presentation
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc


@dataclass(slots=True)
class AccountPermissionDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    new_trace_id: Callable[[], str]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_query_skill: Callable[..., dict[str, Any]]
    apply_permission_change: Callable[..., dict[str, Any]]
    context_state_key: str


async def handle_account_permission_query(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    payload: dict[str, Any],
    deps: AccountPermissionDependencies,
) -> Any:
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    result = await asyncio.to_thread(
        deps.run_query_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        question=content,
        **permission_payloads.query_skill_kwargs(payload),
        timeout=min(float(settings.llm_timeout_seconds), 30.0),
    )
    await deps.publish(
        "workflow.account.permission.query.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    interaction = None
    if result.get("status") == "pending_confirmation":
        pending = permission_presentation.pending_change(result)
        if pending:
            snapshot = await patch_account_permission_context(snapshot, pending, deps=deps)
            interaction = permission_presentation.interaction(pending)
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"account.permission.{result.get('status') or 'ok'}",
        assistant_message=permission_presentation.message(result),
        status=str(snapshot.state.get("status") or "created"),
        interaction=interaction,
        widgets=permission_presentation.widgets(result),
    )


async def submit_account_permission_apply(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    deps: AccountPermissionDependencies,
) -> Any:
    trace_id = trace_id or deps.new_trace_id()
    change_id = permission_apply.change_id(payload)
    context = account_permission_context(snapshot, deps=deps)
    pending = context.get("pendingChange") if isinstance(context.get("pendingChange"), dict) else {}
    if not permission_apply.pending_matches(change_id, pending):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="account.permission.missing_pending_change",
            assistant_message=permission_apply.MISSING_PENDING_MESSAGE,
            status=str(snapshot.state.get("status") or "created"),
        )
    if permission_apply.is_cancelled(payload):
        next_context = {**context}
        next_context.pop("pendingChange", None)
        await deps.session_state.patch_state(str(snapshot.id), {deps.context_state_key: next_context})
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="account.permission.cancelled",
            assistant_message=permission_apply.CANCELLED_MESSAGE,
            status=str(snapshot.state.get("status") or "created"),
        )
    if not permission_apply.is_accepted(payload):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="account.permission.confirmation_required",
            assistant_message=permission_apply.CONFIRMATION_REQUIRED_MESSAGE,
            status=str(snapshot.state.get("status") or "created"),
        )
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    result = await asyncio.to_thread(
        deps.apply_permission_change,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        pending_change=pending,
        timeout=min(float(settings.llm_timeout_seconds), 30.0),
    )
    await deps.publish(
        "workflow.account.permission.apply.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    if result.get("status") == "ok":
        next_context = {**context}
        next_context.pop("pendingChange", None)
        await deps.session_state.patch_state(
            str(snapshot.id),
            {deps.context_state_key: next_context},
        )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"account.permission.apply.{result.get('status') or 'ok'}",
        assistant_message=permission_presentation.message(result),
        status=str(snapshot.state.get("status") or "created"),
        widgets=permission_presentation.widgets(result),
    )


def account_permission_context(
    snapshot: SessionSnapshot | None,
    *,
    deps: AccountPermissionDependencies,
) -> dict[str, Any]:
    if snapshot is None:
        return {}
    context = snapshot.state.get(deps.context_state_key)
    return context if isinstance(context, dict) else {}


async def patch_account_permission_context(
    snapshot: SessionSnapshot,
    pending_change: dict[str, Any],
    *,
    deps: AccountPermissionDependencies,
) -> SessionSnapshot:
    next_context = {
        **account_permission_context(snapshot, deps=deps),
        "pendingChange": pending_change,
        "updatedAt": datetime.now(UTC).isoformat(),
    }
    patched_snapshot = await deps.session_state.patch_state(
        str(snapshot.id),
        {deps.context_state_key: next_context},
    )
    if isinstance(patched_snapshot, SessionSnapshot):
        return patched_snapshot
    return SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={**snapshot.state, deps.context_state_key: next_context},
    )
