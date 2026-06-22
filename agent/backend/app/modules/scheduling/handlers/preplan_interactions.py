"""排产预排产和委外交互状态机。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.modules.scheduling.adapters import action_payloads
from backend.app.modules.scheduling.adapters import query_presentation
from backend.app.modules.scheduling.handlers import actions as action_handler
from backend.app.services.session_state import SessionSnapshot


@dataclass(slots=True)
class SchedulingInteractionDependencies:
    assistant_only: Callable[..., Awaitable[Any]]
    query_scheduling_status: Callable[..., Awaitable[Any]]
    action_deps: action_handler.SchedulingActionDependencies


async def submit_scheduling_interaction(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str,
    deps: SchedulingInteractionDependencies,
) -> Any:
    action_type = str(payload.get("actionType") or payload.get("action_type") or "").strip()
    if action_type in action_payloads.ACTION_TYPE_TO_ACTION:
        return await action_handler.handle_scheduling_action_interaction(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            payload=payload,
            deps=deps.action_deps,
        )
    if action_type == "scheduling.preplan.preview":
        return await _query_preplan_preview(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=payload,
            deps=deps,
        )
    if action_type == "scheduling.outsource.select":
        return await _handle_outsource_select(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=payload,
            deps=deps,
        )
    if action_type != "scheduling.preplan.select":
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.interaction.unsupported",
            assistant_message=f"暂不支持的排产交互动作：{action_type or 'unknown'}。",
            status=str(snapshot.state.get("status") or "created"),
        )
    return await _handle_preplan_select(
        snapshot=snapshot,
        trace_id=trace_id,
        payload=payload,
        deps=deps,
    )


async def _query_preplan_preview(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    return await deps.query_scheduling_status(
        snapshot=snapshot,
        trace_id=trace_id,
        content=str(payload.get("query") or "生成预排产方案"),
        routed_query=str(payload.get("query") or ""),
        routed_payload={
            "intent": "preplan_preview",
            "filters": action_payloads.preplan_preview_filters(payload),
        },
        bearer_token=None,
    )


async def _handle_outsource_select(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    selected = action_payloads.interaction_selected_value(payload)
    preplan = _scheduling_preplan(snapshot)
    if selected == "view_suppliers":
        return await _query_outsource_suppliers(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=payload,
            preplan=preplan,
            deps=deps,
        )
    if selected == "ignore":
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.outsource.ignore",
            assistant_message="已记录为暂不委外。阶段4委外仍需人工确认，后续可重新查看委外建议。",
            status=str(snapshot.state.get("status") or "created"),
        )
    if selected == "accept":
        return await _outsource_selection_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=payload,
            preplan=preplan,
            deps=deps,
        )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.outsource.select.unknown",
        assistant_message="没有识别这一步委外选择，请重新选择“接受建议 / 暂不委外 / 查看候选供应商”。",
        status=str(snapshot.state.get("status") or "created"),
    )


async def _query_outsource_suppliers(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    preplan: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    filters = action_payloads.outsource_supplier_filters(payload, preplan)
    if not filters.get("operation"):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.outsource.suppliers.missing_operation",
            assistant_message="要查询委外候选供应商，请先指定工序名称，例如“热处理”。",
            status=str(snapshot.state.get("status") or "created"),
        )
    return await deps.query_scheduling_status(
        snapshot=snapshot,
        trace_id=trace_id,
        content=str(payload.get("query") or "查看委外候选供应商"),
        bearer_token=None,
        routed_query=str(payload.get("query") or ""),
        routed_payload={"intent": "outsource_suppliers", "filters": filters},
    )


async def _outsource_selection_confirmation(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    preplan: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    values = action_payloads.outsource_selection_confirmation_values(payload, preplan)
    if not values.get("operation") or not values.get("supplier"):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.outsource.confirmation_missing_scope",
            assistant_message="要进入委外写入确认，还需要明确工序和供应商。请先选择候选供应商，或直接说明要委外的工序和供应商。",
            status=str(snapshot.state.get("status") or "created"),
        )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.outsource.confirmation_required",
        assistant_message="委外写入会更新排产系统。请确认工序、供应商和原因无误后再提交。",
        status=str(snapshot.state.get("status") or "created"),
        interaction=action_payloads.outsource_selection_confirmation_interaction(values),
    )


async def _handle_preplan_select(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    payload: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    selected = action_payloads.interaction_selected_value(payload)
    preplan = _scheduling_preplan(snapshot)
    if selected == "view_outsource":
        return await _view_preplan_outsource(
            snapshot=snapshot,
            trace_id=trace_id,
            preplan=preplan,
            deps=deps,
        )
    if selected == "recalculate":
        return await _recalculate_preplan(
            snapshot=snapshot,
            trace_id=trace_id,
            preplan=preplan,
            deps=deps,
        )
    if selected == "formal_schedule":
        return await action_handler.scheduling_action_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type="scheduling.formal_schedule.confirm",
            action="formal_schedule_part",
            values=action_payloads.action_values(payload),
            reason="preplan_select_formal_schedule",
            deps=deps.action_deps,
        )
    if selected == "__formal_schedule_phase2_blocked__":
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.preplan.formal_schedule.blocked_phase2",
            assistant_message="阶段二只生成和展示预排产方案，不会直接生成正式排产。正式排产需要你确认后才会执行。",
            status=str(snapshot.state.get("status") or "created"),
        )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.preplan.select.unknown",
        assistant_message="没有识别这一步排产选择，请重新选择“正式排产 / 查看委外 / 重算”。",
        status=str(snapshot.state.get("status") or "created"),
    )


async def _view_preplan_outsource(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    preplan: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    suggestions = action_payloads.list_dicts(preplan.get("outsourceSuggestions"))
    widgets = [query_presentation.scheduling_outsource_suggestion_widget(suggestions)] if suggestions else []
    message = (
        f"当前预排产方案有 {len(suggestions)} 条委外建议，已在下方卡片展示。"
        if suggestions
        else "当前预排产方案没有返回委外建议。"
    )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.preplan.view_outsource",
        assistant_message=message,
        status=str(snapshot.state.get("status") or "created"),
        widgets=widgets,
        interaction=action_payloads.preplan_outsource_select_interaction(preplan)
        if suggestions
        else None,
    )


async def _recalculate_preplan(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    preplan: dict[str, Any],
    deps: SchedulingInteractionDependencies,
) -> Any:
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.preplan.recalculate.pending",
        assistant_message="请补充新的预排产参数，例如开始时间、交期或指定零件；阶段二会重新生成预排产方案，不会触发正式排产。",
        status=str(snapshot.state.get("status") or "created"),
        interaction=action_payloads.preplan_recalculate_interaction(preplan),
    )


def _scheduling_preplan(snapshot: SessionSnapshot) -> dict[str, Any]:
    preplan = snapshot.state.get("scheduling_preplan")
    return preplan if isinstance(preplan, dict) else {}
