"""委外写操作会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.modules.outsource.adapters import action_payloads
from backend.app.modules.outsource.adapters import action_presentation
from backend.app.services.session_state import SessionSnapshot


@dataclass(slots=True)
class OutsourceActionDependencies:
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_action_skill: Callable[..., dict[str, Any]]
    run_action_sequence: Callable[..., dict[str, Any]]


async def run_outsource_action(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    skill_name: str,
    payload: dict[str, Any],
    deps: OutsourceActionDependencies,
) -> Any:
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not workflow_token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="outsource.action.missing_token",
            assistant_message="委外写操作必须使用 ERP 当前登录 token，不能用 Agent 本地账号代替。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if not settings.procurement_base_url.strip():
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="outsource.action.missing_config",
            assistant_message="尚未配置 ERP 地址，不能执行委外写操作。",
            status=str(snapshot.state.get("status") or "created"),
        )

    await deps.publish(
        "workflow.outsource.action.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"skillName": skill_name, "request": payload},
    )
    if skill_name == "sequence":
        result = await asyncio.to_thread(
            deps.run_action_sequence,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            actions=action_payloads.sequence_actions(payload),
            payload=payload,
            timeout=settings.llm_timeout_seconds,
        )
    else:
        result = await asyncio.to_thread(
            deps.run_action_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            skill_name=skill_name,
            question=content,
            payload=payload,
            timeout=settings.llm_timeout_seconds,
        )
    await deps.publish(
        "workflow.outsource.action.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"outsource.action.{skill_name}",
        assistant_message=action_presentation.outsource_action_message(result),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=action_presentation.outsource_action_ui_actions(result),
    )
