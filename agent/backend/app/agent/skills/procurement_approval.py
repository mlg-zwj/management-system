"""Design-manager approval skills backed by ERP workflow approval APIs."""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills.approval_detail_enrichment import (
    enrich_workflow_detail_with_business_detail,
)
from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.workflow.procurement.client import ProcurementApiClient
from backend.app.workflow.approval.client import ApprovalWorkflowApiClient

APPROVAL_ROLE_KEYS = {
    "admin",
    "design_manager",
}
APPROVAL_PERMISSIONS = {
    "design:order:list",
    "design:order:approve",
    "design:order:edit",
    "workflow:todo:list",
    "workflow:process:query",
}


def read_procurement_approval_context(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    result = run_erp_context_skill(base_url=base_url, token=token, timeout=timeout)
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    return {
        **result,
        "canApprove": can_use_procurement_approval(context),
    }


def can_use_procurement_approval(context: dict[str, Any]) -> bool:
    role_keys = {str(item) for item in _list(context.get("roleKeys")) if item not in (None, "")}
    permissions = {str(item) for item in _list(context.get("permissions")) if item not in (None, "")}
    return bool(role_keys & APPROVAL_ROLE_KEYS or permissions & APPROVAL_PERMISSIONS)


def run_procurement_approval_query(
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
                profile="design_manager_approval",
                page_num=page_num,
                page_size=page_size,
            )
        except Exception:
            client = ProcurementApiClient(base_url, token=token)
            return client.list_design_orders(pageNum=page_num, pageSize=page_size, designTodoOnly=True)
    if query_type == "request_detail":
        if request_id is None:
            raise ValueError("request_id is required for design order detail")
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
        except Exception:
            client = ProcurementApiClient(base_url, token=token)
            return client.get_design_order(request_id)
    raise ValueError(f"unsupported approval query_type: {query_type}")


def run_procurement_approval_action(
    *,
    base_url: str,
    token: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    if action in {"approve", "transfer", "reject"}:
        request_id = payload.get("requestId") or payload.get("request_id")
        if request_id in (None, ""):
            raise ValueError("requestId is required for design order approval")
        task_id = payload.get("taskId") or payload.get("task_id")
        source_mode = str(payload.get("sourceMode") or payload.get("source_mode") or "")
        if task_id not in (None, "") and source_mode == "workflow":
            workflow = ApprovalWorkflowApiClient(base_url, token=token)
            if action == "reject":
                return workflow.reject_task(int(task_id), payload)
            return workflow.approve_task(int(task_id), payload)
        client = ProcurementApiClient(base_url, token=token)
        if action == "reject":
            return client.reject_design_order(
                int(request_id),
                payload={"comment": payload.get("comment") or "设计主管驳回"},
                idempotency_key=str(payload.get("idempotencyKey") or payload.get("idempotency_key") or ""),
            )
        return client.approve_design_order(
            int(request_id),
            idempotency_key=str(payload.get("idempotencyKey") or payload.get("idempotency_key") or ""),
        )
    raise ValueError(f"unsupported approval action: {action}")


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
