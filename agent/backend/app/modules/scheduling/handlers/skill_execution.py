"""排产 skill 执行入口。"""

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
    if skill_decision.skill_name == "scheduling_query":
        if not role_capability(active_role, "schedulingQuery", False):
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.scheduling_query",
                assistant_message="当前会话没有排产查询权限，请从排产人员AI对话入口进入。",
                status=str(snapshot.state.get("status") or "created"),
            )
        return await deps.query_scheduling_status(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            routed_query=skill_decision.query,
            routed_payload=skill_decision.payload or {},
        )

    if skill_decision.skill_name and skill_decision.skill_name.startswith("scheduling_action."):
        if not role_capability(active_role, "schedulingAction", False):
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.scheduling_action",
                assistant_message="当前会话没有排产操作权限，请从排产人员 AI 对话入口进入并通过确认卡操作。",
                status=str(snapshot.state.get("status") or "created"),
            )
        action = skill_decision.skill_name.removeprefix("scheduling_action.")
        return await deps.scheduling_action_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=deps.scheduling_action_type_for_skill(action),
            action=action,
            values=skill_decision.payload or {},
            reason="llm_tool_call_requires_user_confirmation",
        )

    return None
