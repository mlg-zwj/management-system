"""采购文件会话 workflow 运行时编排。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.core.tracing import new_trace_id
from backend.app.workflow.procurement import (
    ProcurementReceiveSiteRequired,
    ProcurementSupplierConfirmationRequired,
    run_procurement_workflow as execute_procurement_workflow,
    run_procurement_workflow_from_split,
    run_procurement_workflow_from_supplier,
)
from backend.app.modules.procurement.handlers.conversation_workflow_local_order import (
    try_publish_local_purchase_order,
)
from backend.app.modules.procurement.handlers.conversation_workflow_transitions import (
    complete_procurement_workflow,
    fail_procurement_workflow,
    pause_for_receive_site,
    pause_for_supplier_confirmation,
    resume_workflow_state,
)


@dataclass(slots=True)
class ProcurementConversationWorkflowRuntimeDependencies:
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    append_message: Callable[..., Awaitable[Any]]
    get_settings: Callable[[], Any]
    resolve_procurement_attachment: Callable[[Any, list[Any]], tuple[Any, Any]]
    publish_purchase_order_from_file: Callable[..., Awaitable[dict[str, Any]]]
    notify_supplier_resident_sessions: Callable[..., Awaitable[None]]
    supplier_inquiry_service_factory: Callable[[], Any]
    send_supplier_inquiry: Callable[..., Awaitable[str | None]]
    procurement_token: Callable[[str | None, str | None], str | None]
    procurement_receive_site_options: Callable[[str], list[dict[str, Any]]]
    procurement_failure_message: Callable[[Exception], str]
    compact_procurement_result: Callable[[dict[str, Any]], dict[str, Any]]
    procurement_success_message: Callable[[dict[str, Any]], str]
    local_purchase_order_message: Callable[[dict[str, Any]], str]
    supplier_inquiry_payload: Callable[..., dict[str, Any]]
    supplier_reply_message: Callable[[dict[str, Any]], str]
    normalize_supplier_response_for_resume: Callable[[Any, dict[str, Any]], dict[str, Any]]
    supplier_range_from_content: Callable[[str], tuple[int | None, int | None]]
    supplier_category_from_content: Callable[[str], str | None]
    list_dicts: Callable[[Any], list[dict[str, Any]]]


async def run_procurement_workflow(
    *,
    snapshot: Any,
    trace_id: str,
    content: str,
    attachments: list[Any],
    bearer_token: str | None,
    deps: ProcurementConversationWorkflowRuntimeDependencies,
) -> Any:
    settings = deps.get_settings()
    try:
        attachment, file_path = deps.resolve_procurement_attachment(snapshot, attachments)
    except ValueError as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.missing_file",
            assistant_message=str(exc),
            status=str(snapshot.state.get("status") or "created"),
        )

    local_publish = await try_publish_local_purchase_order(
        snapshot=snapshot,
        trace_id=trace_id,
        content=content,
        attachment=attachment,
        file_path=file_path,
        deps=deps,
    )
    if local_publish is not None:
        return local_publish

    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not workflow_token:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.missing_token",
            assistant_message=(
                "已识别为采购流程，但没有可用的采购系统 token。请在后端 .env 中配置 "
                "PROCUREMENT_TOKEN，或确认当前请求携带了可被采购系统识别的登录态 token。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    if not settings.procurement_base_url.strip():
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.missing_config",
            assistant_message=(
                "已识别为采购流程，但尚未配置采购系统地址。请在后端环境变量中设置 "
                "PROCUREMENT_BASE_URL，指向提供 /design/upload、/purchase、/material "
                "接口的后端网关。"
            ),
            status=str(snapshot.state.get("status") or "created"),
        )

    workflow_state = {
        "base_url": settings.procurement_base_url.strip(),
        "token": workflow_token,
        "file_path": str(file_path),
        "sheet_type": settings.procurement_sheet_type,
        "receive_site_options": deps.procurement_receive_site_options(
            settings.procurement_receive_site_options
        ),
    }
    await deps.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
    await deps.publish(
        "workflow.procurement.started",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={
            "workflow": "procurement",
            "intent": content,
            "file_id": attachment.file_id,
            "filename": attachment.original_filename,
            "file_path": str(file_path),
            "sheet_type": settings.procurement_sheet_type,
        },
    )

    try:
        result = await asyncio.to_thread(execute_procurement_workflow, workflow_state)
    except ProcurementReceiveSiteRequired as exc:
        return await pause_for_receive_site(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=exc.payload,
            resume_state=exc.resume_state,
            deps=deps,
        )
    except ProcurementSupplierConfirmationRequired as exc:
        return await pause_for_supplier_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            payload=exc.payload,
            resume_state=exc.resume_state,
            deps=deps,
        )
    except Exception as exc:
        failure_message = deps.procurement_failure_message(exc)
        await deps.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_failed",
                "procurement_error": str(exc),
            },
        )
        await deps.publish(
            "workflow.procurement.failed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "workflow": "procurement",
                "error": str(exc),
                "file_id": attachment.file_id,
                "filename": attachment.original_filename,
            },
        )
        return await deps.assistant_only(
            snapshot=await deps.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.failed",
            assistant_message=failure_message,
            status="procurement_failed",
        )

    return await complete_procurement_workflow(
        snapshot=snapshot,
        trace_id=trace_id,
        result=result,
        deps=deps,
    )


async def resume_with_receive_sites(
    *,
    snapshot: Any,
    assignments: list[dict[str, Any]],
    trace_id: str | None,
    bearer_token: str | None,
    deps: ProcurementConversationWorkflowRuntimeDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    state = resume_workflow_state(
        snapshot=snapshot,
        expected_step="receive_site",
        bearer_token=bearer_token,
        deps=deps,
    )
    state["receive_site_assignments"] = assignments
    await deps.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
    await deps.publish(
        "workflow.procurement.receive_site_submitted",
        snapshot=snapshot,
        trace_id=trace_id,
        payload={"assignments": assignments},
    )
    try:
        result = await asyncio.to_thread(run_procurement_workflow_from_split, state)
    except ProcurementSupplierConfirmationRequired as exc:
        return await pause_for_supplier_confirmation(
            snapshot=await deps.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            payload=exc.payload,
            resume_state=exc.resume_state,
            deps=deps,
        )
    except Exception as exc:
        return await fail_procurement_workflow(snapshot, trace_id, exc, deps=deps)
    return await complete_procurement_workflow(snapshot, trace_id, result, deps=deps)

async def resume_with_supplier_response(
    *,
    snapshot: Any,
    response: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    deps: ProcurementConversationWorkflowRuntimeDependencies,
) -> Any:
    trace_id = trace_id or new_trace_id()
    state = resume_workflow_state(
        snapshot=snapshot,
        expected_step="supplier_confirmation",
        bearer_token=bearer_token,
        deps=deps,
    )
    response = deps.normalize_supplier_response_for_resume(snapshot, response)
    responses = deps.list_dicts(state.get("supplier_responses"))
    state["supplier_responses"] = [*responses, response]
    await deps.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
    await deps.publish(
        "workflow.procurement.supplier_response_submitted",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=response,
    )
    await deps.append_message(
        snapshot=snapshot,
        role="assistant",
        content=deps.supplier_reply_message(response),
        trace_id=trace_id,
        event_type="message.assistant.created",
    )
    try:
        result = await asyncio.to_thread(run_procurement_workflow_from_supplier, state)
    except ProcurementSupplierConfirmationRequired as exc:
        return await pause_for_supplier_confirmation(
            snapshot=await deps.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            payload=exc.payload,
            resume_state=exc.resume_state,
            deps=deps,
        )
    except Exception as exc:
        return await fail_procurement_workflow(snapshot, trace_id, exc, deps=deps)
    return await complete_procurement_workflow(snapshot, trace_id, result, deps=deps)
