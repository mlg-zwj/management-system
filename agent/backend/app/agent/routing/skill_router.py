"""Agent skill 路由编排。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.agent.role_profiles import role_capability, role_profile_for_key
from backend.app.agent.skills import available_skill_tools, build_skill_router_system_prompt
from backend.app.llm import LLMRequest


@dataclass(slots=True)
class SkillRouterDependencies:
    llm: Any | None
    publish: Callable[..., Awaitable[Any]]
    next_turn_id: Callable[[Any], int]
    decision_factory: Callable[..., Any]
    explicit_procurement_followup_action_route: Callable[[str], Any]
    can_use_warehouse_query: Callable[[Any, str | None], bool]
    fallback_warehouse_skill_route: Callable[..., Any]
    fallback_part_status_skill_route: Callable[..., Any]
    fallback_account_permission_skill_route: Callable[..., Any]
    fallback_has_procurement_query_intent: Callable[[str], bool]
    extract_procurement_query: Callable[[str], str]
    fallback_has_scheduling_query_intent: Callable[[str], bool]
    infer_scheduling_query_intent: Callable[[str], str]
    extract_warehouse_mold_no: Callable[[str], str]
    is_bare_warehouse_mold_no: Callable[[str, str], bool]
    route_outsource_manager_message: Callable[..., Any]
    extract_outsource_query: Callable[[str], str]
    extract_outsource_project_no: Callable[[str], str | None]
    production_planner_should_query_scheduling: Callable[[str], bool]
    decision_from_tool_calls: Callable[[list[dict[str, Any]], str], Any]
    can_use_skill: Callable[[Any, str | None], bool]


async def route_skill_with_llm(
    *,
    snapshot: Any,
    trace_id: str,
    content: str,
    active_role_key: str | None,
    actor_role: str | None = None,
    deps: SkillRouterDependencies,
) -> Any:
    explicit_action = deps.explicit_procurement_followup_action_route(content)
    if explicit_action.skill_name:
        await _publish_completed(
            deps,
            snapshot=snapshot,
            trace_id=trace_id,
            source=explicit_action.source,
            skill_name=explicit_action.skill_name,
            query=explicit_action.query,
        )
        return explicit_action

    preflight = role_scoped_preflight_route(
        content,
        active_role_key=active_role_key,
        reason="role_scoped_preflight",
        snapshot=snapshot,
        deps=deps,
    )
    if preflight.skill_name:
        await _publish_completed(
            deps,
            snapshot=snapshot,
            trace_id=trace_id,
            source=preflight.source,
            skill_name=preflight.skill_name,
            query=preflight.query,
            error=preflight.error,
        )
        return preflight

    if deps.can_use_warehouse_query(snapshot, actor_role):
        warehouse_preflight = deps.fallback_warehouse_skill_route(
            content,
            reason="warehouse_preflight",
            snapshot=snapshot,
        )
        if warehouse_preflight.skill_name:
            await _publish_completed(
                deps,
                snapshot=snapshot,
                trace_id=trace_id,
                source=warehouse_preflight.source,
                skill_name=warehouse_preflight.skill_name,
                query=warehouse_preflight.query,
                error=warehouse_preflight.error,
            )
            return warehouse_preflight

    if deps.llm is None:
        return fallback_skill_route(
            content,
            reason="llm_not_configured",
            snapshot=snapshot,
            active_role_key=active_role_key,
            deps=deps,
        )

    tools = available_skill_tools(active_role_key)
    request = LLMRequest(
        session_id=snapshot.id,
        user_id=snapshot.user_id,
        conversation_id=snapshot.id,
        turn_id=deps.next_turn_id(snapshot),
        system=build_skill_router_system_prompt(active_role_key),
        messages=[{"role": "user", "content": content}],
        tools=tools,
        tool_choice="auto",
        temperature=0,
        max_tokens=256,
    )
    await deps.publish(
        "workflow.skill.routing.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "activeRole": active_role_key,
            "tools": [tool["function"]["name"] for tool in tools],
        },
    )
    response = await deps.llm.complete(request, trace_id=trace_id)
    decision = deps.decision_from_tool_calls(response.tool_calls, content)
    if decision.skill_name:
        active_profile = role_profile_for_key(active_role_key or "")
        if not deps.can_use_skill(active_profile, decision.skill_name):
            fallback = fallback_skill_route(
                content,
                reason=f"llm_disallowed_{decision.skill_name}",
                snapshot=snapshot,
                active_role_key=active_role_key,
                deps=deps,
            )
            if fallback.skill_name and deps.can_use_skill(active_profile, fallback.skill_name):
                await _publish_completed(
                    deps,
                    snapshot=snapshot,
                    trace_id=trace_id,
                    source=fallback.source,
                    skill_name=fallback.skill_name,
                    query=fallback.query,
                    error=fallback.error,
                )
                return fallback
        await _publish_completed(
            deps,
            snapshot=snapshot,
            trace_id=trace_id,
            source="llm",
            skill_name=decision.skill_name,
            query=decision.query,
            finish_reason=response.finish_reason,
            error_class=response.error_class,
        )
        return decision

    fallback = fallback_skill_route(
        content,
        reason=response.error_class or "llm_no_tool_call",
        snapshot=snapshot,
        active_role_key=active_role_key,
        deps=deps,
    )
    if fallback.skill_name:
        await _publish_completed(
            deps,
            snapshot=snapshot,
            trace_id=trace_id,
            source=fallback.source,
            skill_name=fallback.skill_name,
            query=fallback.query,
            error=fallback.error,
        )
        return fallback

    if response.error_class:
        await _publish_completed(
            deps,
            snapshot=snapshot,
            trace_id=trace_id,
            source=fallback.source,
            skill_name=None,
            query=fallback.query,
            error=fallback.error,
        )
        return fallback

    await _publish_completed(
        deps,
        snapshot=snapshot,
        trace_id=trace_id,
        source="llm",
        skill_name=None,
        finish_reason=response.finish_reason,
    )
    return deps.decision_factory(source="llm")


def fallback_skill_route(
    content: str,
    *,
    reason: str,
    snapshot: Any | None = None,
    active_role_key: str | None = None,
    deps: SkillRouterDependencies,
) -> Any:
    active_profile = role_profile_for_key(active_role_key or "")
    explicit_action = deps.explicit_procurement_followup_action_route(content)
    if _can_use_decision_skill(deps, active_profile, explicit_action):
        explicit_action.error = reason
        return explicit_action

    warehouse_context_decision = deps.fallback_warehouse_skill_route(
        content,
        reason=reason,
        snapshot=snapshot,
        context_only=True,
    )
    if _can_use_decision_skill(deps, active_profile, warehouse_context_decision):
        return warehouse_context_decision

    part_status_decision = deps.fallback_part_status_skill_route(
        content,
        reason=reason,
        snapshot=snapshot,
    )
    if _can_use_decision_skill(deps, active_profile, part_status_decision):
        return part_status_decision

    warehouse_decision = deps.fallback_warehouse_skill_route(
        content,
        reason=reason,
        snapshot=snapshot,
    )
    if _can_use_decision_skill(deps, active_profile, warehouse_decision):
        return warehouse_decision

    account_permission_decision = deps.fallback_account_permission_skill_route(
        content,
        reason=reason,
    )
    if _can_use_decision_skill(deps, active_profile, account_permission_decision):
        return account_permission_decision

    if deps.fallback_has_procurement_query_intent(content):
        return deps.decision_factory(
            skill_name="procurement_query",
            query=deps.extract_procurement_query(content),
            source="fallback",
            error=reason,
        )

    if deps.fallback_has_scheduling_query_intent(content):
        return _scheduling_query_decision(content, reason=reason, deps=deps)

    mold_no = deps.extract_warehouse_mold_no(content)
    if mold_no and deps.is_bare_warehouse_mold_no(content, mold_no):
        return deps.decision_factory(source="fallback", error=reason)

    outsource_decision = _outsource_route_decision(content, reason=reason, deps=deps)
    if outsource_decision.skill_name:
        return outsource_decision
    return deps.decision_factory(source="fallback", error=reason)


def role_scoped_preflight_route(
    content: str,
    *,
    active_role_key: str | None,
    reason: str,
    snapshot: Any | None = None,
    deps: SkillRouterDependencies,
) -> Any:
    active_profile = role_profile_for_key(active_role_key or "")
    part_status_decision = deps.fallback_part_status_skill_route(
        content,
        reason=reason,
        snapshot=snapshot,
    )
    if _can_use_decision_skill(deps, active_profile, part_status_decision):
        return part_status_decision

    if role_capability(active_profile, "warehouseQuery", False):
        warehouse_decision = deps.fallback_warehouse_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
        )
        if _can_use_decision_skill(deps, active_profile, warehouse_decision):
            return warehouse_decision
        mold_no = deps.extract_warehouse_mold_no(content)
        if mold_no and deps.is_bare_warehouse_mold_no(content, mold_no):
            return deps.decision_factory(
                skill_name="warehouse_query",
                query=mold_no,
                payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
                source="fallback",
                error=reason,
            )

    if active_role_key == "outsource_manager":
        outsource_decision = _outsource_route_decision(content, reason=reason, deps=deps)
        if outsource_decision.skill_name:
            return outsource_decision

    if active_role_key == "production_planner" and deps.production_planner_should_query_scheduling(content):
        return _scheduling_query_decision(content, reason=reason, deps=deps)
    return deps.decision_factory(source="fallback", error=reason)


def _scheduling_query_decision(
    content: str,
    *,
    reason: str,
    deps: SkillRouterDependencies,
) -> Any:
    return deps.decision_factory(
        skill_name="scheduling_query",
        query=content,
        payload={"intent": deps.infer_scheduling_query_intent(content), "filters": {}},
        source="fallback",
        error=reason,
    )


def _can_use_decision_skill(deps: SkillRouterDependencies, active_profile: Any, decision: Any) -> bool:
    return bool(decision.skill_name) and deps.can_use_skill(active_profile, decision.skill_name)


def _outsource_route_decision(
    content: str,
    *,
    reason: str,
    deps: SkillRouterDependencies,
) -> Any:
    outsource_route = deps.route_outsource_manager_message(
        content,
        extract_query=lambda: deps.extract_outsource_query(content),
        extract_project_no=lambda: deps.extract_outsource_project_no(content),
    )
    if outsource_route.category != "chat" and outsource_route.skill_name:
        return deps.decision_factory(
            skill_name=outsource_route.skill_name,
            query=outsource_route.query,
            payload=outsource_route.payload,
            source="fallback",
            error=reason,
        )
    return deps.decision_factory(source="fallback", error=reason)


async def _publish_completed(
    deps: SkillRouterDependencies,
    *,
    snapshot: Any,
    trace_id: str,
    source: str | None,
    skill_name: str | None,
    query: str | None = None,
    error: str | None = None,
    finish_reason: str | None = None,
    error_class: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "source": source,
        "skillName": skill_name,
    }
    if query is not None:
        payload["query"] = query
    if error is not None:
        payload["error"] = error
    if finish_reason is not None:
        payload["finishReason"] = finish_reason
    if error_class is not None:
        payload["errorClass"] = error_class
    await deps.publish(
        "workflow.skill.routing.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=payload,
    )
