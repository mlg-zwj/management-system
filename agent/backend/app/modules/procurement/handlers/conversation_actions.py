"""采购写操作会话编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.services.session_state import SessionSnapshot


@dataclass(slots=True)
class ProcurementConversationActionDependencies:
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    procurement_token: Callable[[str | None, str | None], str | None]
    run_erp_context_skill: Callable[..., dict[str, Any]]
    run_action_skill: Callable[..., dict[str, Any]]
    notify_supplier_followup_request: Callable[..., Awaitable[None]]
    procurement_action_message: Callable[[dict[str, Any]], str]
    procurement_action_ui_actions: Callable[[dict[str, Any]], list[dict[str, Any]]]


async def handle_procurement_action(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    bearer_token: str | None,
    skill_name: str,
    payload: dict[str, Any],
    active_role_key: str | None,
    deps: ProcurementConversationActionDependencies,
) -> Any:
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not workflow_token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.action.missing_token",
            assistant_message="采购写操作必须使用 ERP 当前登录 token，不能用 Agent 本地账号代替。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if not settings.procurement_base_url.strip():
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.action.missing_config",
            assistant_message="尚未配置 ERP 地址，不能执行采购写操作。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if not payload:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.action.missing_payload",
            assistant_message=(
                "这个采购动作缺少必要业务参数。请从业务卡片发起，或补充 requestKey、"
                "订单/派发/供应商等真实标识。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    context_result = await asyncio.to_thread(
        deps.run_erp_context_skill,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        timeout=min(float(settings.llm_timeout_seconds), 30.0),
    )
    await deps.publish(
        "workflow.procurement.erp_context.loaded",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "status": context_result.get("status"),
            "context": context_result.get("context") or {},
            "errors": context_result.get("errors") or [],
        },
    )
    if context_result.get("status") not in {"ok"}:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.action.erp_context_failed",
            assistant_message=str(
                context_result.get("message")
                or "无法读取 ERP 当前用户上下文，已停止执行采购写操作。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    action_payload = {
        **payload,
        "question": content,
        "erpContext": context_result.get("context") or {},
        "activeRole": {
            "key": active_role_key,
            "source": "agent_role_profile",
        }
        if active_role_key
        else None,
    }
    await deps.publish(
        "workflow.procurement.action.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"skillName": skill_name, "request": action_payload},
    )
    result = await asyncio.to_thread(
        deps.run_action_skill,
        skill_name=skill_name,
        base_url=settings.procurement_base_url.strip(),
        token=workflow_token,
        payload=action_payload,
        timeout=settings.llm_timeout_seconds,
    )
    await deps.publish(
        "workflow.procurement.action.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    if skill_name == "followup_status" and result.get("status") == "ok":
        await deps.notify_supplier_followup_request(
            action_payload=action_payload,
            result=result,
            trace_id=trace_id,
        )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"procurement.action.{skill_name}",
        assistant_message=deps.procurement_action_message(result),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=deps.procurement_action_ui_actions(result),
    )
