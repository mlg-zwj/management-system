"""采购 skill 执行入口。"""

from __future__ import annotations

from typing import Any

from backend.app.agent.policy import CAPABILITY_PROCUREMENT_QUERY


async def execute_skill_decision(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    actor_role: str | None,
    active_role_key: str | None,
    policy: Any,
    skill_decision: Any,
    deps: Any,
) -> Any | None:
    if skill_decision.skill_name == "procurement_query":
        if not policy.allows(CAPABILITY_PROCUREMENT_QUERY):
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.procurement_query",
                assistant_message="当前角色不能查询采购订单和明细。请使用采购人员账号登录。",
                status=str(snapshot.state.get("status") or "created"),
            )
        return await deps.query_procurement_status(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            actor_role=actor_role,
            active_role_key=active_role_key,
            routed_query=skill_decision.query,
            routed_payload=skill_decision.payload or {},
        )

    if skill_decision.skill_name and skill_decision.skill_name.startswith("procurement_action."):
        return await deps.run_procurement_action(
            snapshot=snapshot,
            trace_id=trace_id,
            content=clean_content,
            bearer_token=bearer_token,
            skill_name=skill_decision.skill_name.removeprefix("procurement_action."),
            payload=skill_decision.payload or {},
            active_role_key=active_role_key,
        )

    if skill_decision.source == "fallback" and deps.has_procurement_intent(clean_content):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.unavailable",
            assistant_message=(
                "当前对话只开放采购查询能力。你可以问“查一下我的采购订单”、"
                "“POxxx 的订单明细”或“我的供应商接单任务”。采购文件上传下单功能当前未开放。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    return None
