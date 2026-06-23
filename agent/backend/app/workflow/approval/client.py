"""ERP 通用审批 workflow HTTP client and Agent-facing adapters."""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.client_transport import (
    ProcurementApiError,
    ProcurementHttpTransport,
    _clean,
    _idempotency_headers,
)

ApprovalWorkflowApiError = ProcurementApiError

DESIGN_APPROVAL_PROCESS_CODES = {
    "design_new_model_approval",
    "design_modify_model_approval",
}
DESIGN_MANAGER_NODE_CODES = {"DESIGN_MANAGER_APPROVAL"}
PURCHASE_MANAGER_NODE_CODES = {"PURCHASE_MANAGER_APPROVAL"}


class ApprovalWorkflowApiClient(ProcurementHttpTransport):
    """Client for ERP generic workflow approval endpoints."""

    def list_my_todos(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/workflow/myTodo", params=_clean(params))

    def get_instance(self, instance_id: int | str) -> dict[str, Any]:
        return self._request("GET", f"/workflow/instance/{instance_id}")

    def get_instance_progress(self, instance_id: int | str) -> dict[str, Any]:
        return self._request("GET", f"/workflow/instances/{instance_id}/progress")

    def get_business_progress(self, business_type: str, business_id: int | str) -> dict[str, Any]:
        return self._request("GET", f"/workflow/business/{business_type}/{business_id}/progress")

    def approve_task(self, task_id: int | str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        return self._request(
            "POST",
            f"/workflow/tasks/{task_id}/approve",
            json=_workflow_action_payload(payload, task_id=task_id, action="approve"),
            headers=_idempotency_headers(payload.get("idempotencyKey")),
        )

    def reject_task(self, task_id: int | str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        return self._request(
            "POST",
            f"/workflow/tasks/{task_id}/reject",
            json=_workflow_action_payload(payload, task_id=task_id, action="reject"),
            headers=_idempotency_headers(payload.get("idempotencyKey")),
        )

    def get_launch_config(self, process_code: str) -> dict[str, Any]:
        return self._request("GET", f"/workflow/process/{process_code}/launchConfig")

    def list_design_order_approval_todos(
        self,
        *,
        profile: str,
        page_num: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        payload = self.list_my_todos(
            businessType="design_order",
            pageNum=page_num,
            pageSize=page_size,
        )
        rows: list[dict[str, Any]] = []
        for row in _rows(payload):
            normalized = _normalize_todo_row(row)
            progress = self._progress_for_todo(normalized)
            if not _is_design_upload_workflow(progress):
                continue
            if not _matches_profile_node(profile, normalized, progress):
                continue
            rows.append(_agent_todo_row(normalized, progress, profile=profile))
        return {**payload, "rows": rows, "records": rows, "total": len(rows)}

    def get_design_order_approval_detail(
        self,
        request_id: int | str,
        *,
        instance_id: int | str | None = None,
    ) -> dict[str, Any]:
        progress = (
            self.get_instance_progress(instance_id)
            if instance_id not in (None, "")
            else self.get_business_progress("design_order", request_id)
        )
        return workflow_progress_detail(progress)

    def _progress_for_todo(self, row: dict[str, Any]) -> dict[str, Any]:
        instance_id = int_or_none(first_non_empty(row, "instanceId", "instance_id"))
        if instance_id is not None:
            return self.get_instance_progress(instance_id)
        business_id = int_or_none(first_non_empty(row, "businessId", "business_id"))
        if business_id is not None:
            return self.get_business_progress("design_order", business_id)
        return {}


WorkflowApprovalApiClient = ApprovalWorkflowApiClient


def workflow_progress_detail(progress: dict[str, Any]) -> dict[str, Any]:
    instance = _dict(progress.get("instance"))
    pending_tasks = _list_dicts(progress.get("pendingTasks"))
    pending_task = pending_tasks[0] if pending_tasks else {}
    request_id = first_non_empty(instance, "businessId", "business_id")
    request_no = first_non_empty(instance, "businessNo", "business_no")
    return {
        "request": {
            "requestId": request_id,
            "id": request_id,
            "requestNo": request_no,
            "businessNo": request_no,
            "title": first_non_empty(instance, "title"),
            "businessType": first_non_empty(instance, "businessType", "business_type"),
            "businessId": request_id,
            "processCode": first_non_empty(instance, "processCode", "process_code", "templateCode"),
            "processName": first_non_empty(instance, "processName", "process_name"),
            "instanceId": first_non_empty(instance, "id", "instanceId"),
            "currentNodeName": first_non_empty(instance, "currentNodeName", "current_node_name"),
            "status": first_non_empty(instance, "status"),
        },
        "task": _agent_task_info(pending_task),
        "workflow": progress,
        "progress": progress,
        "nodes": _list_dicts(progress.get("nodes")),
        "records": _list_dicts(progress.get("records")),
        "pendingTasks": pending_tasks,
        "sourceMode": "workflow",
    }


def _workflow_action_payload(
    payload: dict[str, Any],
    *,
    task_id: int | str,
    action: str,
) -> dict[str, Any]:
    comment = _approval_action_comment(payload, action=action)
    return {
        "taskId": task_id,
        "action": action,
        "comment": comment,
        **({"transferTo": payload.get("transferTo")} if payload.get("transferTo") else {}),
    }


def _approval_action_comment(payload: dict[str, Any], *, action: str) -> str:
    for key in ("comment", "reason"):
        comment = str(payload.get(key) or "").strip()
        if comment:
            return comment
    if action == "reject":
        raise ValueError("审批驳回必须填写明确原因，不能使用默认驳回意见。")
    return "同意"


def _agent_todo_row(
    row: dict[str, Any],
    progress: dict[str, Any],
    *,
    profile: str,
) -> dict[str, Any]:
    instance = _dict(progress.get("instance"))
    node = _node_for_todo(row, progress)
    business_id = first_non_empty(row, "businessId", "business_id") or first_non_empty(
        instance,
        "businessId",
        "business_id",
    )
    business_no = first_non_empty(row, "businessNo", "business_no") or first_non_empty(
        instance,
        "businessNo",
        "business_no",
    )
    process_code = _process_code(progress)
    node_code = first_non_empty(node, "nodeCode", "node_code")
    return {
        **row,
        "requestId": business_id,
        "id": business_id,
        "businessId": business_id,
        "businessType": first_non_empty(row, "businessType", "business_type") or "design_order",
        "requestNo": business_no,
        "businessNo": business_no,
        "orderNo": business_no,
        "title": first_non_empty(row, "title") or first_non_empty(instance, "title"),
        "taskId": first_non_empty(row, "id", "taskId", "task_id"),
        "instanceId": first_non_empty(row, "instanceId", "instance_id")
        or first_non_empty(instance, "id", "instanceId"),
        "processCode": process_code,
        "templateCode": first_non_empty(instance, "templateCode", "template_code") or process_code,
        "processName": first_non_empty(instance, "processName", "process_name"),
        "nodeCode": node_code,
        "nodeName": first_non_empty(row, "nodeName", "node_name")
        or first_non_empty(node, "nodeName", "node_name"),
        "currentNodeName": first_non_empty(instance, "currentNodeName", "current_node_name"),
        "sourceMode": "workflow",
        "workflow": progress,
        "canDesignApprove": profile == "design_manager_approval",
    }


def _agent_task_info(task: dict[str, Any]) -> dict[str, Any]:
    task_id = first_non_empty(task, "id", "taskId", "task_id")
    return {
        **task,
        "taskId": task_id,
        "id": task_id,
        "sourceMode": "workflow",
        "nodeName": first_non_empty(task, "nodeName", "node_name"),
    }


def _is_design_upload_workflow(progress: dict[str, Any]) -> bool:
    return _process_code(progress) in DESIGN_APPROVAL_PROCESS_CODES


def _matches_profile_node(profile: str, row: dict[str, Any], progress: dict[str, Any]) -> bool:
    node = _node_for_todo(row, progress)
    node_code = str(first_non_empty(node, "nodeCode", "node_code") or "").strip()
    node_name = str(
        first_non_empty(row, "nodeName", "node_name")
        or first_non_empty(node, "nodeName", "node_name")
        or ""
    )
    if profile == "purchase_manager_approval":
        return node_code in PURCHASE_MANAGER_NODE_CODES or "采购主管" in node_name
    return node_code in DESIGN_MANAGER_NODE_CODES or "设计主管" in node_name


def _node_for_todo(row: dict[str, Any], progress: dict[str, Any]) -> dict[str, Any]:
    node_id = int_or_none(first_non_empty(row, "nodeId", "node_id"))
    task_id = int_or_none(first_non_empty(row, "id", "taskId", "task_id"))
    if task_id is not None:
        for node in _list_dicts(progress.get("nodes")):
            for user in _list_dicts(node.get("pendingUsers")):
                if int_or_none(first_non_empty(user, "taskId", "id")) == task_id:
                    return node
    if node_id is not None:
        for node in _list_dicts(progress.get("nodes")):
            if int_or_none(first_non_empty(node, "nodeId", "node_id")) == node_id:
                return node
    current_name = str(
        first_non_empty(_dict(progress.get("instance")), "currentNodeName", "current_node_name")
        or ""
    )
    for node in _list_dicts(progress.get("nodes")):
        if first_non_empty(node, "status") in {"pending", "waiting"}:
            return node
        if current_name and current_name == first_non_empty(node, "nodeName", "node_name"):
            return node
    return {}


def _process_code(progress: dict[str, Any]) -> str:
    instance = _dict(progress.get("instance"))
    return str(
        first_non_empty(
            instance,
            "processCode",
            "process_code",
            "templateCode",
            "template_code",
        )
        or ""
    ).strip()


def _normalize_todo_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "id": first_non_empty(row, "id", "taskId", "task_id"),
        "instanceId": first_non_empty(row, "instanceId", "instance_id"),
        "nodeId": first_non_empty(row, "nodeId", "node_id"),
        "nodeName": first_non_empty(row, "nodeName", "node_name"),
        "businessType": first_non_empty(row, "businessType", "business_type"),
        "businessId": first_non_empty(row, "businessId", "business_id"),
        "businessNo": first_non_empty(row, "businessNo", "business_no"),
    }


def _rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    if not isinstance(payload, dict):
        return []
    for key in ("rows", "records", "items", "list"):
        rows = _list_dicts(payload.get(key))
        if rows:
            return rows
    data = payload.get("data")
    return _rows(data) if isinstance(data, (dict, list)) else []


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
