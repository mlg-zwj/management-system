"""Purchase-manager approval skills backed by ERP workflow approval APIs."""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills.approval_detail_enrichment import (
    enrich_workflow_detail_with_business_detail,
)
from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.workflow.procurement.client import ProcurementApiClient
from backend.app.workflow.approval.client import ApprovalWorkflowApiClient

PURCHASE_APPROVAL_ROLE_KEYS = {
    "admin",
    "purchase_manager",
    "purchase_supervisor",
    "purchase_director",
    "entrust_purchase_manager",
    "purchase_approval_manager",
}
PURCHASE_APPROVAL_PERMISSIONS = {
    "purchase:approval:list",
    "purchase:approval:approve",
    "workflow:todo:list",
    "workflow:process:query",
}


def read_purchase_approval_context(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    result = run_erp_context_skill(base_url=base_url, token=token, timeout=timeout)
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    return {
        **result,
        "canApprove": can_use_purchase_approval(context),
    }


def can_use_purchase_approval(context: dict[str, Any]) -> bool:
    role_keys = {str(item) for item in _list(context.get("roleKeys")) if item not in (None, "")}
    permissions = {str(item) for item in _list(context.get("permissions")) if item not in (None, "")}
    return bool(role_keys & PURCHASE_APPROVAL_ROLE_KEYS or permissions & PURCHASE_APPROVAL_PERMISSIONS)


def run_purchase_approval_query(
    *,
    base_url: str,
    token: str,
    query_type: str,
    request_id: int | None = None,
    instance_id: int | str | None = None,
    source_mode: str | None = None,
    page_num: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    if query_type == "todo_list":
        try:
            return ApprovalWorkflowApiClient(base_url, token=token).list_design_order_approval_todos(
                profile="purchase_manager_approval",
                page_num=page_num,
                page_size=page_size,
            )
        except Exception:
            client = ProcurementApiClient(base_url, token=token)
            return client.list_approval_todos(pageNum=page_num, pageSize=page_size)
    if query_type == "request_detail":
        if request_id is None:
            raise ValueError("request_id is required for purchase approval detail")
        workflow_error: Exception | None = None
        try:
            workflow_detail = ApprovalWorkflowApiClient(
                base_url,
                token=token,
            ).get_design_order_approval_detail(request_id, instance_id=instance_id)
            client = ProcurementApiClient(base_url, token=token)
            try:
                business_detail = client.get_design_order(request_id)
            except Exception:
                business_detail = None
            return enrich_workflow_detail_with_business_detail(
                workflow_detail,
                business_detail,
            )
        except Exception as exc:
            workflow_error = exc
        if str(source_mode or "").lower() == "workflow" or instance_id not in (None, ""):
            raise workflow_error
        client = ProcurementApiClient(base_url, token=token)
        return client.get_approval_request(request_id)
    raise ValueError(f"unsupported purchase approval query_type: {query_type}")


def run_purchase_approval_action(
    *,
    base_url: str,
    token: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    task_id = payload.get("taskId") or payload.get("task_id")
    source_mode = str(payload.get("sourceMode") or payload.get("source_mode") or "")
    if task_id not in (None, "") and source_mode == "workflow":
        workflow = ApprovalWorkflowApiClient(base_url, token=token)
        if action == "approve":
            return workflow.approve_task(int(task_id), payload)
        if action == "reject":
            return workflow.reject_task(int(task_id), payload)
        raise ValueError(f"unsupported purchase approval action: {action}")
    client = ProcurementApiClient(base_url, token=token)
    if action == "approve":
        return client.approve_purchase_request(payload)
    if action == "reject":
        return client.reject_purchase_request(payload)
    raise ValueError(f"unsupported purchase approval action: {action}")


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
