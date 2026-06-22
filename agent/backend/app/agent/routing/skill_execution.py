"""Agent skill 决策执行 registry。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.modules.account.handlers import skill_execution as account_skill_execution
from backend.app.modules.outsource.handlers import skill_execution as outsource_skill_execution
from backend.app.modules.part_status.handlers import skill_execution as part_status_skill_execution
from backend.app.modules.procurement.handlers import skill_execution as procurement_skill_execution
from backend.app.modules.scheduling.handlers import skill_execution as scheduling_skill_execution
from backend.app.modules.warehouse.handlers import skill_execution as warehouse_skill_execution


@dataclass(slots=True)
class SkillExecutionDependencies:
    can_use_skill: Callable[[Any, str | None], bool]
    assistant_only: Callable[..., Awaitable[Any]]
    role_skill_denied_message: Callable[[Any, str | None], str]
    can_use_warehouse_query: Callable[[Any, str | None], bool]
    query_part_status: Callable[..., Awaitable[Any]]
    query_account_permission: Callable[..., Awaitable[Any]]
    query_warehouse_inventory: Callable[..., Awaitable[Any]]
    query_outsource_status: Callable[..., Awaitable[Any]]
    run_outsource_followup: Callable[..., Awaitable[Any]]
    run_outsource_exception: Callable[..., Awaitable[Any]]
    run_outsource_action: Callable[..., Awaitable[Any]]
    query_scheduling_status: Callable[..., Awaitable[Any]]
    scheduling_action_confirmation: Callable[..., Awaitable[Any]]
    scheduling_action_type_for_skill: Callable[[str], str]
    query_procurement_status: Callable[..., Awaitable[Any]]
    run_procurement_action: Callable[..., Awaitable[Any]]
    has_procurement_intent: Callable[[str], bool]
    chat_with_llm: Callable[..., Awaitable[Any]]
    is_outsource_query_repeat_request: Callable[[str], bool]
    resolve_outsource_repeat_question: Callable[[Any, str], str]


async def execute_skill_decision(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    actor_role: str | None,
    active_role_key: str | None,
    active_role: Any,
    policy: Any,
    skill_decision: Any,
    deps: SkillExecutionDependencies,
) -> Any:
    if not deps.can_use_skill(active_role, skill_decision.skill_name):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="permission.denied.role_skill",
            assistant_message=deps.role_skill_denied_message(
                active_role,
                skill_decision.skill_name,
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    for executor, kwargs in (
        (
            part_status_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
        (
            account_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
        (
            warehouse_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "actor_role": actor_role,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
        (
            outsource_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "active_role": active_role,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
        (
            scheduling_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "active_role": active_role,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
        (
            procurement_skill_execution.execute_skill_decision,
            {
                "snapshot": snapshot,
                "trace_id": trace_id,
                "clean_content": clean_content,
                "bearer_token": bearer_token,
                "actor_role": actor_role,
                "active_role_key": active_role_key,
                "policy": policy,
                "skill_decision": skill_decision,
                "deps": deps,
            },
        ),
    ):
        response = await executor(**kwargs)
        if response is not None:
            return response

    return await deps.chat_with_llm(
        snapshot=snapshot,
        trace_id=trace_id,
        actor_role=actor_role,
    )
