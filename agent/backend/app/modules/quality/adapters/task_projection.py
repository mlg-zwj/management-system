from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.projection import payload_to_agent_task
from backend.app.platform.tasks.schemas import AgentTaskCreate, AgentTaskStatus

_QUALITY_STATUS_MAP: dict[str, AgentTaskStatus] = {
    "inspection_pending": "pending",
    "quality_hold": "waiting_external",
}


def quality_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "quality_issue",
) -> AgentTaskCreate:
    default_status: AgentTaskStatus = (
        "waiting_external"
        if any(token in task_type for token in ("issue", "exception", "defect"))
        else "pending"
    )
    return payload_to_agent_task(
        payload,
        domain="quality",
        task_type=task_type,
        default_task_type=task_type,
        default_source_biz_type="quality_task",
        default_role_key="quality_user",
        default_status=default_status,
        title_prefix="质量异常" if task_type == "quality_issue" else "质检任务",
        title_keys=("qualityNo", "inspectionNo", "orderNo", "requestNo", "title"),
        source_biz_id_keys=(
            "sourceBizId",
            "source_biz_id",
            "qualityId",
            "qualityNo",
            "inspectionId",
            "inspectionNo",
            "taskId",
            "id",
            "orderNo",
            "requestNo",
        ),
        status_keys=("status", "qualityStatus", "inspectionStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "inspectBefore", "resolveBefore"),
        status_map=_QUALITY_STATUS_MAP,
    )
