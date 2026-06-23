"""AgentService 的采购入口依赖装配。"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from backend.app.agent.skills import (
    run_erp_context_skill,
    run_procurement_action_skill,
    run_procurement_query_skill,
)
from backend.app.config.settings import get_settings
from backend.app.modules.procurement.adapters import (
    approval_payloads,
    approval_presentation,
    approval_presentation_widgets,
)
from backend.app.modules.procurement.adapters import (
    conversation_workflow as procurement_conversation_workflow,
)
from backend.app.modules.procurement.adapters import query_intent as procurement_query_intent
from backend.app.modules.procurement.adapters import trace_query as procurement_trace_query
from backend.app.modules.procurement.adapters.query_presentation import (
    procurement_query_presentation,
)
from backend.app.modules.procurement.handlers import (
    approval_conversation,
    approval_entry,
    approval_runtime,
    conversation_actions,
    conversation_query,
    conversation_workflow_edges,
    conversation_workflow_runtime,
    design_import,
    trace_projection,
)
from backend.app.modules.procurement.dependencies import _get_agent_task_service
from backend.app.modules.procurement.tracing.service import default_procurement_trace_service

PROCUREMENT_FILE_EXTENSIONS = procurement_query_intent.PROCUREMENT_FILE_EXTENSIONS
procurement_token = procurement_query_intent.procurement_token

def workflow_runtime_dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Any],
    publish: Callable[..., Any],
    append_message: Callable[..., Any],
    resolve_procurement_attachment: Callable[..., Any],
    publish_purchase_order_from_file: Callable[..., Any],
    notify_supplier_resident_sessions: Callable[..., Any],
    supplier_inquiry_service_factory: Callable[..., Any],
    send_supplier_inquiry: Callable[..., Any],
    get_settings_fn: Callable[..., Any] = get_settings,
) -> conversation_workflow_runtime.ProcurementConversationWorkflowRuntimeDependencies:
    return conversation_workflow_runtime.ProcurementConversationWorkflowRuntimeDependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        append_message=append_message,
        get_settings=get_settings_fn,
        resolve_procurement_attachment=resolve_procurement_attachment,
        publish_purchase_order_from_file=publish_purchase_order_from_file,
        notify_supplier_resident_sessions=notify_supplier_resident_sessions,
        supplier_inquiry_service_factory=supplier_inquiry_service_factory,
        send_supplier_inquiry=send_supplier_inquiry,
        procurement_token=procurement_query_intent.procurement_token,
        procurement_receive_site_options=(
            procurement_conversation_workflow.procurement_receive_site_options
        ),
        procurement_failure_message=procurement_query_intent.procurement_failure_message,
        compact_procurement_result=procurement_query_intent.compact_procurement_result,
        procurement_success_message=procurement_query_intent.procurement_success_message,
        local_purchase_order_message=(
            procurement_conversation_workflow.local_purchase_order_message
        ),
        supplier_inquiry_payload=conversation_workflow_edges.supplier_inquiry_payload,
        supplier_reply_message=procurement_conversation_workflow.supplier_reply_message,
        normalize_supplier_response_for_resume=(
            procurement_conversation_workflow.normalize_supplier_response_from_snapshot
        ),
        supplier_range_from_content=(
            procurement_conversation_workflow.supplier_range_from_content
        ),
        supplier_category_from_content=(
            procurement_conversation_workflow.supplier_category_from_content
        ),
        list_dicts=procurement_conversation_workflow.list_dicts,
    )

def conversation_query_dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Any],
    publish: Callable[..., Any],
    run_query_skill: Callable[..., Any] = run_procurement_query_skill,
    get_settings_fn: Callable[..., Any] = get_settings,
) -> conversation_query.ProcurementConversationQueryDependencies:
    return conversation_query.ProcurementConversationQueryDependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        get_settings=get_settings_fn,
        procurement_token=procurement_query_intent.procurement_token,
        run_query_skill=run_query_skill,
        extract_procurement_query=procurement_query_intent.extract_procurement_query,
        procurement_detail_query_missing_explicit_order_no=(
            procurement_query_intent.detail_query_missing_explicit_order_no
        ),
        resolve_procurement_followup_query=lambda snapshot, content, query: (
            procurement_query_intent.resolve_procurement_followup_query(
                snapshot.state,
                content,
                query,
            )
        ),
        procurement_query_context_patch=procurement_query_intent.query_context_patch,
        procurement_query_widgets=procurement_query_presentation.query_widgets,
        procurement_query_message=procurement_query_presentation.query_message,
        procurement_query_ui_actions=procurement_query_presentation.query_ui_actions,
        should_query_procurement_trace=procurement_trace_query.should_query_procurement_trace,
        procurement_trace_query_text=procurement_trace_query.procurement_trace_query_text,
        procurement_trace_access_context=procurement_trace_query.trace_access_context_for_role,
        list_procurement_traces=lambda **kwargs: default_procurement_trace_service().list_traces(
            **kwargs
        ),
        procurement_trace_query_message=procurement_trace_query.procurement_trace_query_message,
    )

def conversation_action_dependencies(
    *,
    assistant_only: Callable[..., Any],
    publish: Callable[..., Any],
    notify_supplier_followup_request: Callable[..., Any],
    run_erp_context_skill: Callable[..., Any] = run_erp_context_skill,
    run_action_skill: Callable[..., Any] = run_procurement_action_skill,
    get_settings_fn: Callable[..., Any] = get_settings,
) -> conversation_actions.ProcurementConversationActionDependencies:
    return conversation_actions.ProcurementConversationActionDependencies(
        assistant_only=assistant_only,
        publish=publish,
        get_settings=get_settings_fn,
        procurement_token=procurement_query_intent.procurement_token,
        run_erp_context_skill=run_erp_context_skill,
        run_action_skill=run_action_skill,
        notify_supplier_followup_request=notify_supplier_followup_request,
        procurement_action_message=procurement_query_presentation.action_message,
        procurement_action_ui_actions=procurement_query_presentation.action_ui_actions,
    )


async def project_purchase_approval_to_buyer_task(
    *,
    approval: dict[str, Any],
    trace_id: str,
    session_state: Any,
    event_store: Any,
    publish: Callable[..., Any],
) -> dict[str, Any]:
    return await approval_entry.project_purchase_approval_to_buyer_task(
        approval=approval,
        trace_id=trace_id,
        session_state=session_state,
        event_store=event_store,
        publish=publish,
        buyer_task_payload_from_purchase_approval=(
            approval_payloads.buyer_task_payload_from_purchase_approval
        ),
        json_snapshot=approval_payloads.json_snapshot,
    )


def approval_entry_dependencies(
    *,
    active_role_profile: Callable[..., Any],
    approval_conversation_dependencies: Callable[..., Any],
) -> approval_entry.ApprovalEntryDependencies:
    return approval_entry.ApprovalEntryDependencies(
        active_role_profile=active_role_profile,
        approval_conversation_dependencies=approval_conversation_dependencies,
    )


def approval_conversation_dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Any],
    publish: Callable[..., Any],
    project_purchase_approval_to_buyer_task: Callable[..., Any],
) -> approval_conversation.ApprovalConversationDependencies:
    return approval_conversation.ApprovalConversationDependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        procurement_token=procurement_query_intent.procurement_token,
        procurement_failure_message=procurement_query_intent.procurement_failure_message,
        approval_context_reader=approval_runtime.context_reader,
        approval_query_runner=approval_runtime.query_runner,
        approval_action_runner=approval_runtime.action_runner,
        approval_state_key=approval_runtime.state_key,
        approval_event_prefix=approval_runtime.event_prefix,
        approval_status=approval_runtime.status,
        approval_state=approval_runtime.state,
        load_current_approval_todos=approval_runtime.load_current_todos,
        approval_rows=approval_presentation.approval_rows,
        current_approval_rows=approval_presentation.current_approval_rows,
        approval_selected_row=approval_presentation.approval_selected_row,
        approval_permission_message=approval_presentation.approval_permission_message,
        approval_list_message=approval_presentation.approval_list_message,
        approval_detail_widget=approval_presentation_widgets.approval_detail_widget,
        approval_action_interaction=approval_presentation.approval_action_interaction,
        approval_result_message=approval_presentation.approval_result_message,
        load_purchase_split_detail=approval_entry.load_purchase_split_detail,
        record_design_approval_submitted_trace=(
            trace_projection.record_design_approval_submitted_trace
        ),
        project_purchase_approval_to_buyer_task=project_purchase_approval_to_buyer_task,
        buyer_projection_summary=approval_payloads.buyer_projection_summary,
        int_or_none=approval_payloads.int_or_none,
        agent_tasks=_get_agent_task_service(),
    )


def design_import_dependencies(
    *,
    session_state: Any,
    assistant_only: Callable[..., Any],
    publish: Callable[..., Any],
) -> design_import.DesignImportDependencies:
    return design_import.dependencies(
        session_state=session_state,
        assistant_only=assistant_only,
        publish=publish,
        procurement_token=procurement_query_intent.procurement_token,
        procurement_failure_message=procurement_query_intent.procurement_failure_message,
        agent_tasks=_get_agent_task_service(),
    )


def resolve_procurement_attachment(
    *,
    snapshot: Any,
    attachments: list[Any],
    resolve_attachment_path: Callable[..., Path | None],
    attachment_factory: type[Any],
) -> tuple[Any, Path]:
    return procurement_query_intent.resolve_procurement_attachment(
        snapshot,
        attachments,
        resolve_attachment_path=resolve_attachment_path,
        attachment_factory=attachment_factory,
    )


async def publish_local_purchase_order_from_file(**kwargs: Any) -> dict[str, Any]:
    return await conversation_workflow_edges.publish_local_purchase_order_from_file(**kwargs)


def procurement_supplier_inquiry_service() -> Any:
    return conversation_workflow_edges.procurement_supplier_inquiry_service()


async def send_supplier_inquiry(
    *,
    inquiry_id: str,
    payload: dict[str, Any],
) -> str | None:
    settings = get_settings()
    return await conversation_workflow_edges.send_supplier_inquiry(
        inquiry_id=inquiry_id,
        payload=payload,
        webhook_url=settings.procurement_supplier_inquiry_webhook_url,
    )
