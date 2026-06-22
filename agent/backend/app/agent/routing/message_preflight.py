"""角色专属消息前置分派。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class MessagePreflightDependencies:
    assistant_only: Callable[..., Awaitable[Any]]
    run_scheduling_action_from_pending: Callable[..., Awaitable[Any]]
    scheduling_action_confirmation_from_text: Callable[..., Awaitable[Any]]
    query_scheduling_status: Callable[..., Awaitable[Any]]
    scheduling_context: Callable[[Any], dict[str, Any]]
    infer_scheduling_query_intent: Callable[[str], str]
    scheduling_is_text_confirmation: Callable[[str], bool]
    scheduling_should_write: Callable[[str], bool]
    scheduling_should_query: Callable[[str], bool]
    scheduling_should_continue: Callable[..., bool]
    scheduling_filters_from_text: Callable[..., dict[str, Any]]
    scheduling_extract_part_no: Callable[..., str]
    route_outsource_manager_message: Callable[..., Any]
    should_rerun_outsource_query: Callable[[Any, str], bool]
    resolve_outsource_repeat_question: Callable[[Any, str], str]
    query_outsource_status: Callable[..., Awaitable[Any]]
    chat_with_llm: Callable[..., Awaitable[Any]]
    extract_outsource_query: Callable[[str], str]
    extract_outsource_project_no: Callable[[str], str | None]
    decision_factory: Callable[..., Any]


@dataclass(slots=True)
class MessagePreflightResult:
    response: Any | None = None
    skill_decision: Any | None = None


async def resolve_role_preflight(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    active_role_key: str | None,
    actor_role: str | None,
    bearer_token: str | None,
    deps: MessagePreflightDependencies,
) -> MessagePreflightResult:
    if active_role_key == "production_planner":
        return await _resolve_production_planner_preflight(
            snapshot=snapshot,
            trace_id=trace_id,
            clean_content=clean_content,
            bearer_token=bearer_token,
            deps=deps,
        )

    if active_role_key == "outsource_manager":
        return await _resolve_outsource_manager_preflight(
            snapshot=snapshot,
            trace_id=trace_id,
            clean_content=clean_content,
            actor_role=actor_role,
            bearer_token=bearer_token,
            deps=deps,
        )

    return MessagePreflightResult()


async def _resolve_production_planner_preflight(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    deps: MessagePreflightDependencies,
) -> MessagePreflightResult:
    if deps.scheduling_is_text_confirmation(clean_content):
        pending = snapshot.state.get("scheduling_pending_confirmation")
        if isinstance(pending, dict) and pending.get("actionType"):
            return MessagePreflightResult(
                response=await deps.run_scheduling_action_from_pending(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    pending=pending,
                    content=clean_content,
                )
            )

    if deps.scheduling_should_write(clean_content):
        return MessagePreflightResult(
            response=await deps.scheduling_action_confirmation_from_text(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
            )
        )

    context = deps.scheduling_context(snapshot)
    if deps.scheduling_should_query(clean_content) or deps.scheduling_should_continue(
        clean_content,
        context=context,
    ):
        intent = deps.infer_scheduling_query_intent(clean_content)
        if (
            intent == "list_orders"
            and str(context.get("pendingIntent") or "") == "part_operations"
            and deps.scheduling_extract_part_no(clean_content, context=context)
        ):
            intent = "part_operations"
        return MessagePreflightResult(
            response=await deps.query_scheduling_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                routed_query=clean_content,
                routed_payload={
                    "intent": intent,
                    "filters": deps.scheduling_filters_from_text(
                        clean_content,
                        context=context,
                    ),
                },
                bearer_token=bearer_token,
            )
        )

    return MessagePreflightResult(
        response=await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.domain_only",
            assistant_message=(
                "当前排产人员 AI 对话已关闭通用 LLM 兜底，只处理排产域确定性入口。"
                "可以问“查看待排产工单”“查看某工单工序/工时”“查看机台排程”；"
                "如果要生成生产工单，请在排产人员对话里输入“哪些工单可下达”触发工单候选卡片。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )
    )


async def _resolve_outsource_manager_preflight(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    actor_role: str | None,
    bearer_token: str | None,
    deps: MessagePreflightDependencies,
) -> MessagePreflightResult:
    l1_route = deps.route_outsource_manager_message(
        clean_content,
        extract_query=lambda: deps.extract_outsource_query(clean_content),
        extract_project_no=lambda: deps.extract_outsource_project_no(clean_content),
    )
    if l1_route.category == "chat" and deps.should_rerun_outsource_query(
        snapshot,
        clean_content,
    ):
        repeat_question = deps.resolve_outsource_repeat_question(snapshot, clean_content)
        skill_decision = deps.decision_factory(
            skill_name="outsource_query",
            query=deps.extract_outsource_query(repeat_question),
            source="outsource_l1.repeat",
        )
        return MessagePreflightResult(
            response=await deps.query_outsource_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=repeat_question,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
            )
        )
    if l1_route.category == "chat":
        return MessagePreflightResult(
            response=await deps.chat_with_llm(
                snapshot=snapshot,
                trace_id=trace_id,
                actor_role=actor_role,
            )
        )
    if l1_route.category == "action" and not l1_route.skill_name:
        return MessagePreflightResult(
            response=await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="outsource.action.missing_intent",
                assistant_message=(
                    "已识别为委外写操作，但未匹配到具体动作。"
                    "请补充项目号（如 E26-0001）或模具号（如 M250238），并说明要执行："
                    "项目决策、询价加工商、定标选标、原料发料或成品收货。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        )
    return MessagePreflightResult(
        skill_decision=deps.decision_factory(
            skill_name=l1_route.skill_name,
            query=l1_route.query,
            payload=l1_route.payload,
            source=l1_route.source,
        )
    )
