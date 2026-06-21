from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.tasks.projection import payload_to_agent_task
from backend.app.platform.tasks.schemas import AgentTaskCreate, AgentTaskStatus

_WAREHOUSE_STATUS_MAP: dict[str, AgentTaskStatus] = {
    "arrival_pending": "pending",
}


def warehouse_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "warehouse_inbound_confirm",
) -> AgentTaskCreate:
    return payload_to_agent_task(
        payload,
        domain="warehouse",
        task_type=task_type,
        default_task_type=task_type,
        default_source_biz_type="warehouse_task",
        default_role_key="warehouse_user",
        default_status="pending",
        title_prefix="库存核对" if "inventory" in task_type or "stock" in task_type else "入库确认",
        title_keys=("inboundNo", "arrivalNo", "stockNo", "orderNo", "requestNo", "materialNo"),
        source_biz_id_keys=(
            "sourceBizId",
            "source_biz_id",
            "taskId",
            "id",
            "inboundId",
            "inboundNo",
            "arrivalNo",
            "stockNo",
            "orderId",
            "orderNo",
            "requestNo",
            "materialNo",
        ),
        status_keys=("status", "inboundStatus", "arrivalStatus", "stockStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "expectedArrivalTime", "arrivalAt"),
        status_map=_WAREHOUSE_STATUS_MAP,
    )
