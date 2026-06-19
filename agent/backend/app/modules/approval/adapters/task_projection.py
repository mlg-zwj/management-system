from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.projection import payload_to_agent_task
from backend.app.platform.tasks.schemas import AgentTaskCreate


def approval_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "approval_step",
) -> AgentTaskCreate:
    return payload_to_agent_task(
        payload,
        domain="approval",
        task_type=task_type,
        default_task_type=task_type,
        default_source_biz_type="approval_task",
        default_role_key="purchase_manager",
        default_status="pending",
        title_prefix="审批任务",
        title_keys=("approvalNo", "requestNo", "orderNo", "workflowName", "title"),
        source_biz_id_keys=(
            "sourceBizId",
            "source_biz_id",
            "workflowStepId",
            "stepId",
            "approvalId",
            "approvalNo",
            "taskId",
            "id",
            "requestNo",
            "orderNo",
        ),
        status_keys=("status", "approvalStatus", "stepStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "approveBefore", "approvalDeadline"),
    )
