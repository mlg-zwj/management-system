"""委外 skill 执行入口。"""

from __future__ import annotations

from typing import Any

from backend.app.agent.role_profiles import role_capability


async def execute_skill_decision(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    active_role: Any,
    skill_decision: Any,
    deps: Any,
) -> Any | None:
    if skill_decision.skill_name == "outsource_query":
        if not role_capability(active_role, "outsourceManagement", False):
            return await _permission_denied(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.outsource_query",
                message="当前会话没有委外主管查询权限，请从委外主管 AI 对话入口进入。",
                deps=deps,
            )
        query_content = clean_content
        if deps.is_outsource_query_repeat_request(clean_content):
            query_content = deps.resolve_outsource_repeat_question(snapshot, clean_content)
        return await deps.query_outsource_status(
            snapshot=snapshot,
            trace_id=trace_id,
            content=query_content,
            bearer_token=bearer_token,
            routed_query=skill_decision.query,
        )

    if skill_decision.skill_name == "outsource_followup":
        if not role_capability(active_role, "outsourceManagement", False):
            return await _permission_denied(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.outsource_followup",
                message="当前会话没有委外跟单权限，请从委外主管 AI 对话入口进入。",
                deps=deps,
            )
        return await deps.run_outsource_followup(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            routed_query=skill_decision.query,
        )

    if skill_decision.skill_name == "outsource_exception":
        if not role_capability(active_role, "outsourceManagement", False):
            return await _permission_denied(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.outsource_exception",
                message="当前会话没有委外异常处理权限，请从委外主管 AI 对话入口进入。",
                deps=deps,
            )
        return await deps.run_outsource_exception(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            routed_query=skill_decision.query,
        )

    if skill_decision.skill_name and skill_decision.skill_name.startswith("outsource_action."):
        if not role_capability(active_role, "outsourceManagement", False):
            return await _permission_denied(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.outsource_action",
                message="当前会话没有委外写操作权限，请从委外主管 AI 对话入口进入。",
                deps=deps,
            )
        return await deps.run_outsource_action(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            skill_name=skill_decision.skill_name.removeprefix("outsource_action."),
            payload=skill_decision.payload or {},
        )

    return None


async def _permission_denied(
    *,
    snapshot: Any,
    trace_id: str,
    decision: str,
    message: str,
    deps: Any,
) -> Any:
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=decision,
        assistant_message=message,
        status=str(snapshot.state.get("status") or "created"),
    )
