from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.projection import payload_to_agent_task
from backend.app.platform.tasks.schemas import AgentTaskCreate, AgentTaskStatus


def outsource_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "outsource_exception",
) -> AgentTaskCreate:
    default_status: AgentTaskStatus = "waiting_external" if "exception" in task_type else "pending"
    return payload_to_agent_task(
        payload,
        domain="outsource",
        task_type=task_type,
        default_task_type=task_type,
        default_source_biz_type="outsource_task",
        default_role_key="outsource_manager",
        default_status=default_status,
        title_prefix="委外异常" if task_type == "outsource_exception" else "委外跟进",
        title_keys=("outsourceNo", "processOrderNo", "orderNo", "requestNo", "title"),
        source_biz_id_keys=(
            "sourceBizId",
            "source_biz_id",
            "outsourceId",
            "outsourceNo",
            "processOrderId",
            "processOrderNo",
            "taskId",
            "id",
            "orderNo",
            "requestNo",
        ),
        status_keys=("status", "outsourceStatus", "exceptionStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "expectedRecoveryAt", "recoveryAt"),
    )
