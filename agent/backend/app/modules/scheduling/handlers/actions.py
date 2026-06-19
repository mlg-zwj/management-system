"""排产写操作确认后的执行编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from backend.app.modules.scheduling.adapters import action_payloads
from backend.app.modules.scheduling.adapters import action_presentation
from backend.app.modules.scheduling.adapters import query_intent
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.scheduling.client import SchedulingApiClient, SchedulingApiError

UTC = timezone.utc


@dataclass(slots=True)
class SchedulingActionDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    run_action_skill: Callable[..., dict[str, Any]]
    can_run_action: Callable[[SessionSnapshot], bool]


async def handle_scheduling_action_interaction(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    action_type: str,
    payload: dict[str, Any],
    deps: SchedulingActionDependencies,
) -> Any:
    if not deps.can_run_action(snapshot):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="permission.denied.scheduling_action",
            assistant_message="当前会话没有排产操作权限，只有排产人员 production_planner 可以执行正式排产或委外处理。",
            status=str(snapshot.state.get("status") or "created"),
        )
    action = action_payloads.action_for_action_type(action_type)
    if not action:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.action.unsupported",
            assistant_message=f"暂不支持的排产确认动作：{action_type or 'unknown'}。",
            status=str(snapshot.state.get("status") or "created"),
        )
    values = _values_with_context(snapshot, action_payloads.action_values(payload))
    if payload.get("confirmed") is False:
        return await scheduling_action_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
            reason="confirm_action_without_confirmed_flag",
            deps=deps,
        )
    values["confirmed"] = True
    return await run_confirmed_scheduling_action(
        snapshot=snapshot,
        trace_id=trace_id,
        action_type=action_type,
        action=action,
        values=values,
        deps=deps,
    )


async def scheduling_action_confirmation_from_text(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    content: str,
    deps: SchedulingActionDependencies,
) -> Any:
    if query_intent.scheduling_text_mentions_exception_action(content):
        action = "create_exception"
    else:
        action = (
            "outsource_operation"
            if query_intent.scheduling_text_mentions_outsource(content)
            else "formal_schedule_part"
        )
    action_type = action_payloads.action_type_for_skill(action)
    values = _values_with_context(
        snapshot,
        query_intent.scheduling_filters_from_text(content, context=_scheduling_context(snapshot)),
    )
    return await scheduling_action_confirmation(
        snapshot=snapshot,
        trace_id=trace_id,
        action_type=action_type,
        action=action,
        values=values,
        reason="text_write_intent_requires_confirmation",
        deps=deps,
    )


async def run_scheduling_action_from_pending(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    pending: dict[str, Any],
    content: str,
    deps: SchedulingActionDependencies,
) -> Any:
    expires_at = str(pending.get("expiresAt") or "").strip()
    if expires_at:
        try:
            expires = datetime.fromisoformat(expires_at)
        except ValueError:
            expires = None
        if expires is not None and expires < datetime.now(UTC):
            await deps.session_state.patch_state(
                str(snapshot.id),
                {"scheduling_pending_confirmation": {}},
            )
            return await deps.assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.action.confirmation_expired",
                assistant_message="这次排产确认已过期，未执行。请重新从方案卡片发起确认。",
                status=str(snapshot.state.get("status") or "created"),
            )
    action_type = str(pending.get("actionType") or "").strip()
    action = str(
        pending.get("action") or action_payloads.action_for_action_type(action_type) or ""
    ).strip()
    values = pending.get("payload") if isinstance(pending.get("payload"), dict) else {}
    values = {**values, "confirmed": True, "confirmationText": content}
    return await run_confirmed_scheduling_action(
        snapshot=snapshot,
        trace_id=trace_id,
        action_type=action_type,
        action=action,
        values=values,
        deps=deps,
    )


async def scheduling_action_confirmation(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    action_type: str,
    action: str,
    values: dict[str, Any],
    reason: str,
    deps: SchedulingActionDependencies,
) -> Any:
    if not deps.can_run_action(snapshot):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="permission.denied.scheduling_action",
            assistant_message="当前会话没有排产操作权限，未生成排产确认卡。",
            status=str(snapshot.state.get("status") or "created"),
        )
    values = _values_with_context(snapshot, values)
    if action in {"formal_schedule_part", "formal_schedule_batch"} and not (
        values.get("action") or values.get("operation") or values.get("scheduleAction")
    ):
        values["action"] = "run"
    settings = deps.get_settings()
    enrichment_error = await enrich_formal_action_values(action, values, settings)
    if enrichment_error:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.action.{action}.missing_part",
            assistant_message=enrichment_error,
            status=str(snapshot.state.get("status") or "created"),
        )
    values["idempotencyKey"] = action_payloads.ensure_idempotency_key(
        action,
        values,
        snapshot.id,
    )
    missing = action_payloads.missing_action_scope(action, values)
    if missing:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.action.{action}.missing_scope",
            assistant_message=(
                "排产操作缺少必要业务范围，未生成确认卡，也未执行。"
                f"缺少字段：{', '.join(missing)}。请先从预排产结果或明确的订单/零件/工序卡片发起。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )
    pending = {
        "actionType": action_type,
        "action": action,
        "idempotencyKey": values["idempotencyKey"],
        "payload": values,
        "reason": reason,
        "expiresAt": (datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
    }
    await deps.session_state.patch_state(
        str(snapshot.id),
        {"scheduling_pending_confirmation": pending},
    )
    await deps.publish(
        "workflow.scheduling.action.confirmation_required",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=pending,
    )
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision="scheduling.action.confirmation_required",
        assistant_message=action_payloads.confirmation_message(action, values),
        status=str(snapshot.state.get("status") or "created"),
        interaction=action_payloads.confirmation_interaction(action_type, action, values),
    )


async def run_confirmed_scheduling_action(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    action_type: str,
    action: str,
    values: dict[str, Any],
    deps: SchedulingActionDependencies,
) -> Any:
    if not deps.can_run_action(snapshot):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="permission.denied.scheduling_action",
            assistant_message="当前会话没有排产操作权限，未执行。",
            status=str(snapshot.state.get("status") or "created"),
        )
    values = _values_with_context(snapshot, values)
    values["confirmed"] = True
    if action in {"formal_schedule_part", "formal_schedule_batch"} and not (
        values.get("action") or values.get("operation") or values.get("scheduleAction")
    ):
        values["action"] = "run"
    settings = deps.get_settings()
    enrichment_error = await enrich_formal_action_values(action, values, settings)
    if enrichment_error:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.action.{action}.missing_part",
            assistant_message=enrichment_error,
            status=str(snapshot.state.get("status") or "created"),
        )
    values["idempotencyKey"] = action_payloads.ensure_idempotency_key(
        action,
        values,
        snapshot.id,
    )
    missing = action_payloads.missing_action_scope(action, values)
    if missing:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.action.{action}.missing_scope",
            assistant_message=(
                "排产操作缺少必要业务范围，未执行。"
                f"缺少字段：{', '.join(missing)}。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )
    await deps.publish(
        "workflow.scheduling.action.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "actionType": action_type,
            "action": action,
            "request": action_payloads.request_summary(values),
        },
    )
    result = await asyncio.to_thread(
        deps.run_action_skill,
        action=action,
        base_url=settings.scheduling_base_url.strip(),
        token=settings.scheduling_api_token.strip(),
        payload=action_payloads.action_skill_payload(values),
        confirmed=True,
        idempotency_key=values["idempotencyKey"],
        timeout=settings.scheduling_write_timeout_seconds,
    )
    await deps.publish(
        "workflow.scheduling.action.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=result,
    )
    state_patch = {
        "scheduling_pending_confirmation": {},
        "scheduling_last_action_result": {
            "actionType": action_type,
            "action": action,
            "status": result.get("status"),
            "idempotencyKey": result.get("idempotencyKey"),
            "updatedAt": datetime.now(UTC).isoformat(),
        },
    }
    await deps.session_state.patch_state(str(snapshot.id), state_patch)
    widgets = action_presentation.scheduling_action_widgets(result) or [
        action_presentation.scheduling_action_result_widget(result)
    ]
    return await deps.assistant_only(
        snapshot=snapshot,
        trace_id=trace_id,
        decision=f"scheduling.action.{action}",
        assistant_message=action_presentation.scheduling_action_message(result),
        status=str(snapshot.state.get("status") or "created"),
        ui_actions=action_presentation.scheduling_action_ui_actions(result),
        widgets=widgets,
    )


def _values_with_context(snapshot: SessionSnapshot, values: dict[str, Any]) -> dict[str, Any]:
    return action_payloads.values_with_context(
        values,
        context=_scheduling_context(snapshot),
        preplan=_scheduling_preplan(snapshot),
    )


def _scheduling_context(snapshot: SessionSnapshot) -> dict[str, Any]:
    context = snapshot.state.get("scheduling_context")
    return context if isinstance(context, dict) else {}


def _scheduling_preplan(snapshot: SessionSnapshot) -> dict[str, Any]:
    preplan = snapshot.state.get("scheduling_preplan")
    return preplan if isinstance(preplan, dict) else {}


async def enrich_formal_action_values(
    action: str,
    values: dict[str, Any],
    settings: Any,
) -> str | None:
    if action == "formal_schedule_batch":
        return await _enrich_batch_action_values(values, settings)
    if action != "formal_schedule_part" or action_payloads.has_part(values):
        return None
    order = action_payloads.order_value(values)
    if not order:
        return None
    base_url = str(getattr(settings, "scheduling_base_url", "") or "").strip()
    if not base_url:
        return "已识别为正式排产，但尚未配置排产系统地址，无法自动读取工单零件。"
    try:
        response = await asyncio.to_thread(
            _fetch_order_parts,
            base_url,
            str(getattr(settings, "scheduling_api_token", "") or "").strip(),
            float(getattr(settings, "scheduling_timeout_seconds", 60.0) or 60.0),
            order,
        )
    except SchedulingApiError as exc:
        return f"未能读取工单 {order} 的零件列表，正式排产未执行。排产系统返回：{exc.message}"
    except httpx.HTTPError as exc:
        return f"未能连接排产系统读取工单 {order} 的零件列表，正式排产未执行。原因：{exc}"

    part = action_payloads.preferred_part(action_payloads.parts_from_response(response))
    if not part:
        return f"工单 {order} 没有返回可排产零件，正式排产未执行。请先在排产工作台确认该工单的零件列表。"
    values["part"] = part
    values["autoSelectedPart"] = part
    return None


async def _enrich_batch_action_values(
    values: dict[str, Any],
    settings: Any,
) -> str | None:
    if action_payloads.has_orders(values):
        return None
    batch_scope = str(values.get("batchScope") or values.get("batch_scope") or "").strip()
    if batch_scope != "pending_orders":
        return None
    base_url = str(getattr(settings, "scheduling_base_url", "") or "").strip()
    if not base_url:
        return "已识别为批量正式排产，但尚未配置排产系统地址，无法读取待排产工单。"
    try:
        response = await asyncio.to_thread(
            _fetch_orders,
            base_url,
            str(getattr(settings, "scheduling_api_token", "") or "").strip(),
            float(getattr(settings, "scheduling_timeout_seconds", 60.0) or 60.0),
            "pending",
        )
    except SchedulingApiError as exc:
        return f"未能读取待排产工单列表，批量正式排产未执行。排产系统返回：{exc.message}"
    except httpx.HTTPError as exc:
        return f"未能连接排产系统读取待排产工单列表，批量正式排产未执行。原因：{exc}"
    orders = action_payloads.order_names_from_response(response)
    if not orders:
        return "排产系统没有返回待排产工单，批量正式排产未执行。"
    values["orders"] = orders
    values["autoSelectedOrders"] = orders
    return None


def _fetch_order_parts(
    base_url: str,
    token: str,
    timeout: float,
    order: str,
) -> dict[str, Any]:
    client = SchedulingApiClient(base_url, token=token, timeout=timeout)
    return client.list_parts(order=order)


def _fetch_orders(
    base_url: str,
    token: str,
    timeout: float,
    status: str,
) -> dict[str, Any]:
    client = SchedulingApiClient(base_url, token=token, timeout=timeout)
    return client.list_orders(status=status)
