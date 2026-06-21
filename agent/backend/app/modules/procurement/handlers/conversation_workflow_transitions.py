"""采购会话 workflow 的等待、恢复、失败和完成状态转换。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, Protocol


class ConversationWorkflowTransitionDependencies(Protocol):
    session_state: Any
    assistant_only: Callable[..., Awaitable[Any]]
    publish: Callable[..., Awaitable[Any]]
    supplier_inquiry_service_factory: Callable[[], Any]
    send_supplier_inquiry: Callable[..., Awaitable[str | None]]
    procurement_token: Callable[[str | None, str | None], str | None]
    procurement_receive_site_options: Callable[[str], list[dict[str, Any]]]
    procurement_failure_message: Callable[[Exception], str]
    compact_procurement_result: Callable[[dict[str, Any]], dict[str, Any]]
    procurement_success_message: Callable[[dict[str, Any]], str]
    supplier_inquiry_payload: Callable[..., dict[str, Any]]
    get_settings: Callable[[], Any]


def resume_workflow_state(
    *,
    snapshot: Any,
    expected_step: str,
    bearer_token: str | None,
    deps: ConversationWorkflowTransitionDependencies,
) -> dict[str, Any]:
    workflow = snapshot.state.get("procurement_workflow")
    if not isinstance(workflow, dict) or workflow.get("step") != expected_step:
        raise ValueError("当前采购流程不在可恢复的等待状态。")
    resume_state = workflow.get("resume_state")
    if not isinstance(resume_state, dict):
        raise ValueError("当前采购流程缺少恢复状态。")
    settings = deps.get_settings()
    workflow_token = deps.procurement_token(bearer_token, settings.procurement_token)
    if not workflow_token:
        raise ValueError("没有可用的采购系统 token，无法恢复采购流程。")
    return {
        **resume_state,
        "base_url": settings.procurement_base_url.strip(),
        "token": workflow_token,
        "sheet_type": settings.procurement_sheet_type,
        "receive_site_options": deps.procurement_receive_site_options(
            settings.procurement_receive_site_options
        ),
    }


async def pause_for_receive_site(
    *,
    snapshot: Any,
    trace_id: str,
    payload: dict[str, Any],
    resume_state: dict[str, Any],
    deps: ConversationWorkflowTransitionDependencies,
) -> Any:
    workflow = {
        "workflow": "procurement",
        "step": "receive_site",
        "requestId": payload.get("requestId"),
        "requestNo": payload.get("requestNo"),
        "receiveSiteSelection": payload,
        "resume_state": resume_state,
    }
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_waiting_receive_site",
            "procurement_workflow": workflow,
        },
    )
    await deps.publish(
        "workflow.procurement.receive_site_required",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=payload,
    )
    return await deps.assistant_only(
        snapshot=await deps.session_state.get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="workflow.procurement.receive_site_required",
        assistant_message="采购流程已到拆单阶段，需要为拆单分组选择收货点后继续。",
        status="procurement_waiting_receive_site",
    )


async def pause_for_supplier_confirmation(
    *,
    snapshot: Any,
    trace_id: str,
    payload: dict[str, Any],
    resume_state: dict[str, Any],
    deps: ConversationWorkflowTransitionDependencies,
) -> Any:
    inquiry_service = deps.supplier_inquiry_service_factory()
    inquiry = await inquiry_service.create(
        session_id=snapshot.id,
        trace_id=trace_id,
        payload=payload,
        resume_state=resume_state,
    )
    inquiry_payload = deps.supplier_inquiry_payload(
        inquiry_id=str(inquiry.id),
        payload=payload,
    )
    workflow = {
        "workflow": "procurement",
        "step": "supplier_confirmation",
        "requestId": payload.get("requestId"),
        "requestNo": payload.get("requestNo"),
        "supplierInquiry": inquiry_payload,
        "supplierInquiryId": str(inquiry.id),
        "resume_state": resume_state,
    }
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_waiting_supplier",
            "procurement_workflow": workflow,
        },
    )
    send_error = await deps.send_supplier_inquiry(
        inquiry_id=str(inquiry.id),
        payload=inquiry_payload,
    )
    if send_error:
        await inquiry_service.mark_send_failed(str(inquiry.id), error=send_error)
        inquiry_payload["sendError"] = send_error
    else:
        await inquiry_service.mark_sent(str(inquiry.id))
    await deps.publish(
        "workflow.procurement.supplier_inquiry_sent",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=inquiry_payload,
    )
    supplier = payload.get("currentSupplier")
    supplier_name = supplier.get("supplierName") if isinstance(supplier, dict) else None
    if inquiry_payload.get("requiresPrice") is False:
        prompt_message = (
            f"已向供应商 {supplier_name or '当前候选供应商'} 发起接单确认，"
            "询价单已包含价格，等待供应商确认是否接单。"
        )
    else:
        prompt_message = (
            f"已向供应商 {supplier_name or '当前候选供应商'} 发起询价，"
            "等待供应商回复报价并确认是否接单，交期按订单要求执行。"
        )
    return await deps.assistant_only(
        snapshot=await deps.session_state.get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="workflow.procurement.supplier_inquiry_sent",
        assistant_message=prompt_message,
        status="procurement_waiting_supplier",
    )


async def fail_procurement_workflow(
    snapshot: Any,
    trace_id: str,
    exc: Exception,
    *,
    deps: ConversationWorkflowTransitionDependencies,
) -> Any:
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
        payload={"workflow": "procurement", "error": str(exc)},
    )
    return await deps.assistant_only(
        snapshot=await deps.session_state.get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="workflow.procurement.failed",
        assistant_message=failure_message,
        status="procurement_failed",
    )


async def complete_procurement_workflow(
    snapshot: Any,
    trace_id: str,
    result: dict[str, Any],
    *,
    deps: ConversationWorkflowTransitionDependencies,
) -> Any:
    compact_result = deps.compact_procurement_result(result)
    await deps.session_state.patch_state(
        str(snapshot.id),
        {
            "status": "procurement_completed",
            "procurement_workflow": compact_result,
        },
    )
    await deps.publish(
        "workflow.procurement.completed",
        snapshot=snapshot,
        trace_id=trace_id,
        payload=compact_result,
    )
    return await deps.assistant_only(
        snapshot=await deps.session_state.get_session(str(snapshot.id)),
        trace_id=trace_id,
        decision="workflow.procurement",
        assistant_message=deps.procurement_success_message(compact_result),
        status="procurement_completed",
    )
