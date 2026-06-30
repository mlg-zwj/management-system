"""采购/设计审批会话编排。"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.app.core.tracing import new_trace_id
from backend.app.modules.procurement.adapters import (
    approval_payloads,
    approval_submission_state,
    design_task_projection,
)
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.services.session_state import SessionSnapshot

DESIGN_MANAGER_APPROVAL_PROFILE = "design_manager_approval"
PURCHASE_MANAGER_APPROVAL_PROFILE = "purchase_manager_approval"
GENERAL_MANAGER_PRICE_APPROVAL_PROFILE = "general_manager_price_approval"
logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ApprovalConversationDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[None]]
    procurement_token: Callable[[str | None, str | None], str | None]
    procurement_failure_message: Callable[[Exception], str]
    approval_context_reader: Callable[[str], Callable[..., Any]]
    approval_query_runner: Callable[[str], Callable[..., Any]]
    approval_action_runner: Callable[[str], Callable[..., Any]]
    approval_state_key: Callable[[str], str]
    approval_event_prefix: Callable[[str], str]
    approval_status: Callable[[str, str], str]
    approval_state: Callable[[SessionSnapshot, str], dict[str, Any]]
    load_current_approval_todos: Callable[[str, str, str], dict[str, Any]]
    approval_rows: Callable[[Any], list[dict[str, Any]]]
    current_approval_rows: Callable[[str, list[dict[str, Any]]], list[dict[str, Any]]]
    approval_selected_row: Callable[[dict[str, Any], int], dict[str, Any]]
    approval_permission_message: Callable[[str], str]
    approval_list_message: Callable[[str, list[dict[str, Any]]], str]
    approval_detail_widget: Callable[[str, dict[str, Any]], dict[str, Any]]
    approval_action_interaction: Callable[[str, dict[str, Any], dict[str, Any]], dict[str, Any]]
    approval_result_message: Callable[[str, dict[str, Any]], str]
    load_purchase_split_detail: Callable[..., Awaitable[dict[str, Any] | None]]
    record_design_approval_submitted_trace: Callable[[dict[str, Any]], Awaitable[None]]
    int_or_none: Callable[[Any], int | None]
    agent_tasks: AgentTaskService | None = None


async def bootstrap_approval_flow(
    *,
    snapshot: SessionSnapshot,
    trace_id: str | None,
    bearer_token: str | None,
    profile: str,
    settings: Any,
    deps: ApprovalConversationDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.missing_token",
            assistant_message="读取主管审批待办需要有效登录凭证，请重新登录后再进入审批会话。",
            status=str(snapshot.state.get("status") or "created"),
        )
    context_result = await asyncio.to_thread(
        deps.approval_context_reader(profile),
        base_url=settings.procurement_base_url.strip(),
        token=token,
        timeout=settings.llm_timeout_seconds,
    )
    if context_result.get("canApprove") is not True:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.permission_denied",
            assistant_message=deps.approval_permission_message(profile),
            status=str(snapshot.state.get("status") or "created"),
        )
    rows_payload = await asyncio.to_thread(
        deps.load_current_approval_todos,
        profile,
        settings.procurement_base_url.strip(),
        token,
    )
    rows = deps.current_approval_rows(profile, deps.approval_rows(rows_payload))
    state = {
        "status": "listed",
        "profile": profile,
        "context": context_result.get("context") or {},
        "rows": rows,
        "total": len(rows),
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": deps.approval_status(profile, "listed"),
            deps.approval_state_key(profile): state,
        },
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        f"{deps.approval_event_prefix(profile)}.listed",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=state,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision=f"{deps.approval_event_prefix(profile)}.listed",
        assistant_message=deps.approval_list_message(profile, rows),
        status=deps.approval_status(profile, "listed"),
    )


async def open_approval_detail(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    profile: str,
    settings: Any,
    deps: ApprovalConversationDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    request_id = deps.int_or_none(payload.get("requestId") or payload.get("request_id"))
    instance_id = deps.int_or_none(payload.get("instanceId") or payload.get("instance_id"))
    if request_id is None:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.detail_missing_request",
            assistant_message="请选择一条包含 requestId 的审批待办后再查看详情。",
            status=str(snapshot.state.get("status") or deps.approval_status(profile, "listed")),
        )
    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.missing_token",
            assistant_message="读取审批详情需要有效登录凭证，请重新登录后再试。",
            status=str(snapshot.state.get("status") or deps.approval_status(profile, "listed")),
        )
    detail = await asyncio.to_thread(
        deps.approval_query_runner(profile),
        base_url=settings.procurement_base_url.strip(),
        token=token,
        query_type="request_detail",
        request_id=request_id,
        instance_id=instance_id,
        source_mode=payload.get("sourceMode") or payload.get("source_mode"),
    )
    current = deps.approval_state(snapshot, profile)
    selected = {**deps.approval_selected_row(current, request_id), **payload}
    if not (payload.get("taskId") or payload.get("task_id")):
        selected.pop("taskId", None)
        selected.pop("task_id", None)
    state = {
        **current,
        "status": "detail_loaded",
        "selectedRequestId": request_id,
        "selected": selected,
        "detail": detail,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": deps.approval_status(profile, "detail"),
            deps.approval_state_key(profile): state,
        },
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        f"{deps.approval_event_prefix(profile)}.detail_loaded",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=state,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision=f"{deps.approval_event_prefix(profile)}.detail_loaded",
        assistant_message="",
        status=deps.approval_status(profile, "detail"),
        widgets=[deps.approval_detail_widget(profile, detail)],
        interaction=deps.approval_action_interaction(profile, detail, selected),
    )


async def submit_approval_action(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    profile: str,
    settings: Any,
    deps: ApprovalConversationDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    action = approval_payloads.approval_action(payload)
    current_state = deps.approval_state(snapshot, profile)
    detail = current_state.get("detail") if isinstance(current_state.get("detail"), dict) else {}
    selected = (
        current_state.get("selected")
        if isinstance(current_state.get("selected"), dict)
        else {}
    )
    request_id = approval_payloads.approval_action_request_id(payload, detail, selected)
    if request_id is None:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.action_missing_request",
            assistant_message="当前没有可提交审批动作的 requestId，请先打开审批详情。",
            status=str(snapshot.state.get("status") or deps.approval_status(profile, "detail")),
        )
    selected = {**deps.approval_selected_row(current_state, request_id), **selected}
    token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.missing_token",
            assistant_message="提交审批需要有效登录凭证，请重新登录后再试。",
            status=str(snapshot.state.get("status") or deps.approval_status(profile, "detail")),
        )
    scope = approval_payloads.approval_action_task_scope(payload, detail, selected)
    task_id = scope.get("taskId")
    source_mode = scope.get("sourceMode")
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE and task_id in (None, ""):
        try:
            refreshed_detail = await asyncio.to_thread(
                deps.approval_query_runner(profile),
                base_url=settings.procurement_base_url.strip(),
                token=token,
                query_type="request_detail",
                request_id=request_id,
            )
        except Exception:
            refreshed_detail = None
        if isinstance(refreshed_detail, dict):
            detail = refreshed_detail
            refreshed_scope = approval_payloads.approval_action_task_scope(
                {},
                detail,
                selected,
                fallback_source_mode=source_mode,
            )
            task_id = refreshed_scope.get("taskId")
            source_mode = refreshed_scope.get("sourceMode")
            request_id = approval_payloads.approval_action_request_id(
                {},
                detail,
                selected,
                fallback=request_id,
            )
    idempotency_key = approval_payloads.approval_idempotency_key(
        payload,
        profile=profile,
        request_id=request_id,
        action=action,
    )
    erp_payload = approval_payloads.approval_erp_payload(
        payload,
        request_id=request_id,
        task_id=task_id,
        source_mode=source_mode,
        action=action,
        idempotency_key=idempotency_key,
    )
    try:
        result = await asyncio.to_thread(
            deps.approval_action_runner(profile),
            base_url=settings.procurement_base_url.strip(),
            token=token,
            action=action,
            payload=erp_payload,
        )
    except Exception as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"{deps.approval_event_prefix(profile)}.action_failed",
            assistant_message=deps.procurement_failure_message(exc),
            status=str(snapshot.state.get("status") or deps.approval_status(profile, "detail")),
        )
    success = approval_payloads.approval_success_payload(
        profile=profile,
        action=action,
        request_id=request_id,
        detail=detail,
        result=result,
        selected=selected,
        idempotency_key=idempotency_key,
        erp_payload=erp_payload,
        submitted_at=datetime.now(timezone.utc).isoformat(),
    )
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE and action == "approve":
        try:
            await deps.record_design_approval_submitted_trace(success)
        except Exception:  # noqa: BLE001 - trace 投影失败不应影响审批主流程。
            logger.exception("procurement_trace_design_approval_projection_failed")
        await _notify_design_user_design_approval(
            deps=deps,
            success=success,
            trace_id=trace_id,
        )
        await _close_design_rework_task(deps=deps, success=success)
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE and action == "reject":
        await _upsert_design_rework_task(deps=deps, success=success)
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE and action == "approve":
        split_detail = await deps.load_purchase_split_detail(
            base_url=settings.procurement_base_url.strip(),
            token=token,
            request_id=request_id,
        )
        if isinstance(split_detail, dict):
            success["splitDetail"] = split_detail
        success["buyerProjection"] = {
            "source": "erp_realtime_execution",
            "status": "erp_realtime",
            "requestId": request_id,
            "requestNo": approval_payloads.first_non_empty(
                success,
                "requestNo",
                "businessNo",
                "orderNo",
            ),
        }
    try:
        refreshed_rows_payload = await asyncio.to_thread(
            deps.load_current_approval_todos,
            profile,
            settings.procurement_base_url.strip(),
            token,
        )
    except Exception as exc:
        refreshed_rows_payload = approval_submission_state.fallback_rows_payload(
            current_state,
            request_id,
        )
        success["refreshError"] = str(exc)
    refreshed_rows = approval_submission_state.submitted_rows(
        profile,
        refreshed_rows_payload,
        request_id,
    )
    refreshed_state = approval_submission_state.submitted_approval_state(
        current_state,
        profile,
        refreshed_rows,
        success,
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    success["approvalState"] = refreshed_state
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": deps.approval_status(profile, "listed"),
            deps.approval_state_key(profile): refreshed_state,
        },
    )
    fresh_snapshot = await deps.session_state.get_session(str(snapshot.id))
    await deps.publish(
        f"{deps.approval_event_prefix(profile)}.submitted",
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=success,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision=f"{deps.approval_event_prefix(profile)}.submitted",
        assistant_message=deps.approval_result_message(profile, success),
        status=deps.approval_status(profile, "submitted"),
    )


async def _notify_design_user_design_approval(
    *,
    deps: ApprovalConversationDependencies,
    success: dict[str, Any],
    trace_id: str,
) -> None:
    request_no = str(success.get("requestNo") or success.get("requestId") or "当前申请").strip()
    message = f"设计主管已审批你提交的设计上传申请{request_no}。"
    try:
        owner = await deps.session_state.ensure_role_resident_identity("design_user")
        target = await deps.session_state.ensure_role_resident_session(
            role_key="design_user",
            user_id=owner.id,
            title="设计人员常驻会话",
            welcome="这里是 设计人员常驻会话。系统会在这里持续发送相关任务和协同提醒。",
            extra_state={
                "roleResidentLabel": "设计人员",
                "roleResidentTitle": "设计人员常驻会话",
            },
        )
        await deps.assistant_only(
            snapshot=target,
            trace_id=trace_id,
            decision="workflow.procurement.design_manager_approval.design_user_notified",
            assistant_message=message,
            status=str(target.state.get("status") or "design_user_resident_idle"),
        )
    except Exception:  # noqa: BLE001 - 通知失败不应影响审批主流程。
        logger.exception("procurement_design_user_approval_notification_failed")


async def _upsert_design_rework_task(
    *,
    deps: ApprovalConversationDependencies,
    success: dict[str, Any],
) -> None:
    if deps.agent_tasks is None:
        return
    task = design_task_projection.design_approval_rework_task(success)
    if task is None:
        return
    try:
        await deps.agent_tasks.upsert_task_by_source(task, event_type="design_approval.rework.projected")
    except Exception:  # noqa: BLE001 - 返工待办投影失败不影响审批主流程。
        logger.exception("procurement_design_approval_rework_task_projection_failed")


async def _close_design_rework_task(
    *,
    deps: ApprovalConversationDependencies,
    success: dict[str, Any],
) -> None:
    if deps.agent_tasks is None:
        return
    task = design_task_projection.design_approval_rework_resolved_task(success)
    if task is None:
        return
    try:
        await deps.agent_tasks.upsert_task_by_source(task, event_type="design_approval.rework.resolved")
    except Exception:  # noqa: BLE001 - 返工待办关闭失败不影响审批主流程。
        logger.exception("procurement_design_approval_rework_task_close_failed")
