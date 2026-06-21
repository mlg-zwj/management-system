"""Agent routing dependency assembly.

AgentService owns request/session boundaries. This module owns the reusable
routing dependency wiring so new workflow domains do not keep growing
AgentService with route-specific branch glue.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.agent import session_runtime
from backend.app.agent.routing import message_preflight, skill_execution, skill_router
from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.routing.types import SkillRoutingDecision
from backend.app.agent.skills.outsource_l1_router import (
    classify_outsource_l1,
    is_outsource_query_repeat_request,
    route_outsource_manager_message,
)
from backend.app.modules.account.adapters import permission_intent as account_permission_intent
from backend.app.modules.outsource.adapters import action_payloads as outsource_action_payloads
from backend.app.modules.outsource.adapters import query_intent as outsource_query_intent
from backend.app.modules.part_status.adapters import query_intent as part_status_query_intent
from backend.app.modules.procurement.adapters import query_intent as procurement_query_intent
from backend.app.modules.scheduling.adapters import action_payloads as scheduling_action_payloads
from backend.app.modules.scheduling.adapters import query_intent as scheduling_query_intent
from backend.app.modules.scheduling.adapters import runtime_context as scheduling_runtime_context
from backend.app.modules.warehouse.adapters import query_intent as warehouse_query_intent
from backend.app.modules.warehouse.adapters import query_routing as warehouse_query_routing


@dataclass(slots=True)
class RoutingDependencyContext:
    llm: Any | None
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    next_turn_id: Callable[[Any], int]
    can_use_skill: Callable[[Any, str | None], bool]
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
    query_procurement_status: Callable[..., Awaitable[Any]]
    run_procurement_action: Callable[..., Awaitable[Any]]
    chat_with_llm: Callable[..., Awaitable[Any]]
    run_scheduling_action_from_pending: Callable[..., Awaitable[Any]]
    scheduling_action_confirmation_from_text: Callable[..., Awaitable[Any]]


def skill_router_dependencies(ctx: RoutingDependencyContext) -> skill_router.SkillRouterDependencies:
    return skill_router.SkillRouterDependencies(
        llm=ctx.llm,
        publish=ctx.publish,
        next_turn_id=ctx.next_turn_id,
        decision_factory=SkillRoutingDecision,
        explicit_procurement_followup_action_route=lambda content: (
            procurement_query_intent.explicit_procurement_followup_action_route(
                content,
                decision_factory=SkillRoutingDecision,
            )
        ),
        can_use_warehouse_query=ctx.can_use_warehouse_query,
        fallback_warehouse_skill_route=lambda content, reason, snapshot=None, context_only=False: (
            warehouse_query_routing.fallback_skill_route(
                content,
                reason=reason,
                snapshot=snapshot,
                context_only=context_only,
                decision_factory=SkillRoutingDecision,
            )
        ),
        fallback_part_status_skill_route=lambda content, reason, snapshot=None: (
            part_status_query_intent.fallback_skill_route(
                content,
                reason=reason,
                snapshot=snapshot,
                decision_factory=SkillRoutingDecision,
            )
        ),
        fallback_account_permission_skill_route=lambda content, reason: (
            account_permission_intent.fallback_skill_route(
                content,
                reason=reason,
                decision_factory=SkillRoutingDecision,
            )
        ),
        fallback_has_procurement_query_intent=lambda content: (
            procurement_query_intent.fallback_has_procurement_query_intent(
                content,
                scheduling_order_code_re=scheduling_query_intent.SCHEDULING_ORDER_CODE_RE,
            )
        ),
        extract_procurement_query=procurement_query_intent.extract_procurement_query,
        fallback_has_scheduling_query_intent=lambda content: (
            scheduling_query_intent.fallback_has_scheduling_query_intent(
                content,
                has_procurement_query_intent=(
                    procurement_query_intent.fallback_has_procurement_query_intent(
                        content,
                        scheduling_order_code_re=scheduling_query_intent.SCHEDULING_ORDER_CODE_RE,
                    )
                ),
            )
        ),
        infer_scheduling_query_intent=scheduling_query_intent.infer_scheduling_query_intent,
        extract_warehouse_mold_no=warehouse_query_intent.extract_warehouse_mold_no,
        is_bare_warehouse_mold_no=warehouse_query_intent.is_bare_warehouse_mold_no,
        route_outsource_manager_message=route_outsource_manager_message,
        extract_outsource_query=outsource_query_intent.extract_outsource_query,
        extract_outsource_project_no=outsource_action_payloads.extract_project_no,
        production_planner_should_query_scheduling=(
            scheduling_query_intent.production_planner_should_query_scheduling
        ),
        decision_from_tool_calls=skill_tool_calls.decision_from_tool_calls,
        can_use_skill=ctx.can_use_skill,
    )


def skill_execution_dependencies(
    ctx: RoutingDependencyContext,
) -> skill_execution.SkillExecutionDependencies:
    return skill_execution.SkillExecutionDependencies(
        can_use_skill=ctx.can_use_skill,
        assistant_only=ctx.assistant_only,
        role_skill_denied_message=ctx.role_skill_denied_message,
        can_use_warehouse_query=ctx.can_use_warehouse_query,
        query_part_status=ctx.query_part_status,
        query_account_permission=ctx.query_account_permission,
        query_warehouse_inventory=ctx.query_warehouse_inventory,
        query_outsource_status=ctx.query_outsource_status,
        run_outsource_followup=ctx.run_outsource_followup,
        run_outsource_exception=ctx.run_outsource_exception,
        run_outsource_action=ctx.run_outsource_action,
        query_scheduling_status=ctx.query_scheduling_status,
        scheduling_action_confirmation=ctx.scheduling_action_confirmation,
        scheduling_action_type_for_skill=scheduling_action_payloads.action_type_for_skill,
        query_procurement_status=ctx.query_procurement_status,
        run_procurement_action=ctx.run_procurement_action,
        has_procurement_intent=procurement_query_intent.has_procurement_intent,
        chat_with_llm=ctx.chat_with_llm,
        is_outsource_query_repeat_request=is_outsource_query_repeat_request,
        resolve_outsource_repeat_question=lambda snapshot, content: (
            outsource_query_intent.resolve_outsource_repeat_question_for_snapshot(
                snapshot,
                content,
                history_reader=session_runtime.conversation_history,
                is_repeat_request=is_outsource_query_repeat_request,
                classify_query=classify_outsource_l1,
            )
        ),
    )


def message_preflight_dependencies(
    ctx: RoutingDependencyContext,
) -> message_preflight.MessagePreflightDependencies:
    return message_preflight.MessagePreflightDependencies(
        assistant_only=ctx.assistant_only,
        run_scheduling_action_from_pending=ctx.run_scheduling_action_from_pending,
        scheduling_action_confirmation_from_text=(
            ctx.scheduling_action_confirmation_from_text
        ),
        query_scheduling_status=ctx.query_scheduling_status,
        scheduling_context=scheduling_runtime_context.scheduling_context,
        infer_scheduling_query_intent=scheduling_query_intent.infer_scheduling_query_intent,
        scheduling_is_text_confirmation=scheduling_query_intent.is_scheduling_text_confirmation,
        scheduling_should_write=scheduling_query_intent.production_planner_should_write_scheduling,
        scheduling_should_query=scheduling_query_intent.production_planner_should_query_scheduling,
        scheduling_should_continue=(
            scheduling_query_intent.production_planner_should_continue_scheduling
        ),
        scheduling_filters_from_text=scheduling_query_intent.scheduling_filters_from_text,
        scheduling_extract_part_no=scheduling_query_intent.extract_scheduling_part_no,
        route_outsource_manager_message=route_outsource_manager_message,
        should_rerun_outsource_query=lambda snapshot, content: (
            outsource_query_intent.should_rerun_outsource_query_for_snapshot(
                snapshot,
                content,
                history_reader=session_runtime.conversation_history,
                is_repeat_request=is_outsource_query_repeat_request,
                classify_query=classify_outsource_l1,
            )
        ),
        resolve_outsource_repeat_question=lambda snapshot, content: (
            outsource_query_intent.resolve_outsource_repeat_question_for_snapshot(
                snapshot,
                content,
                history_reader=session_runtime.conversation_history,
                is_repeat_request=is_outsource_query_repeat_request,
                classify_query=classify_outsource_l1,
            )
        ),
        query_outsource_status=ctx.query_outsource_status,
        chat_with_llm=ctx.chat_with_llm,
        extract_outsource_query=outsource_query_intent.extract_outsource_query,
        extract_outsource_project_no=outsource_action_payloads.extract_project_no,
        decision_factory=SkillRoutingDecision,
    )
