"""业务模块 payload 到统一任务平台的 adapter。"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from backend.app.platform.tasks.schemas import AgentTaskCreate, AgentTaskStatus

UTC = timezone.utc

_STATUS_MAP: dict[str, AgentTaskStatus] = {
    "0": "pending",
    "1": "in_progress",
    "2": "done",
    "active": "in_progress",
    "approved": "approved",
    "arrival_pending": "pending",
    "awaiting": "pending",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "closed": "done",
    "completed": "done",
    "confirmed": "done",
    "done": "done",
    "failed": "cancelled",
    "in_progress": "in_progress",
    "inspection_pending": "pending",
    "pending": "pending",
    "processing": "in_progress",
    "quality_hold": "waiting_external",
    "rejected": "rejected",
    "resolved": "done",
    "reviewing": "in_progress",
    "submitted": "in_progress",
    "timeout": "waiting_external",
    "waiting": "waiting_external",
    "waiting_external": "waiting_external",
    "待处理": "pending",
    "处理中": "in_progress",
    "待审批": "pending",
    "已通过": "approved",
    "已驳回": "rejected",
    "异常": "waiting_external",
    "超时": "waiting_external",
    "已完成": "done",
    "已关闭": "done",
    "已取消": "cancelled",
}

_WAITING_EXTERNAL_TOKENS = (
    "exception",
    "hold",
    "timeout",
    "waiting_external",
    "异常",
    "超时",
)
_IN_PROGRESS_TOKENS = ("processing", "in_progress", "reviewing", "shipping", "处理中")
_DONE_TOKENS = ("done", "closed", "completed", "resolved", "已完成", "已关闭")
_REJECTED_TOKENS = ("rejected", "denied", "驳回", "拒绝")
_CANCELLED_TOKENS = ("cancelled", "canceled", "void", "取消")


def warehouse_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "warehouse_inbound_confirm",
) -> AgentTaskCreate:
    """把仓库到货、入库、库存核查 payload 映射为统一任务。"""

    record = _payload_dict(payload)
    biz_id = _source_biz_id(
        record,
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
    )
    return _build_task(
        record,
        domain="warehouse",
        default_task_type=task_type,
        default_source_biz_type="warehouse_task",
        default_role_key="warehouse_user",
        default_status="pending",
        title_prefix="库存核对" if "inventory" in task_type or "stock" in task_type else "入库确认",
        title_keys=(
            "inboundNo",
            "arrivalNo",
            "stockNo",
            "orderNo",
            "requestNo",
            "materialNo",
        ),
        source_biz_id=biz_id,
        status_keys=("status", "inboundStatus", "arrivalStatus", "stockStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "expectedArrivalTime", "arrivalAt"),
    )


def approval_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "approval_step",
) -> AgentTaskCreate:
    """把 ERP 审批待办 payload 映射为统一任务。"""

    record = _payload_dict(payload)
    biz_id = _source_biz_id(
        record,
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
    )
    return _build_task(
        record,
        domain="approval",
        default_task_type=task_type,
        default_source_biz_type="approval_task",
        default_role_key="purchase_manager",
        default_status="pending",
        title_prefix="审批任务",
        title_keys=("approvalNo", "requestNo", "orderNo", "workflowName", "title"),
        source_biz_id=biz_id,
        status_keys=("status", "approvalStatus", "stepStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "approveBefore", "approvalDeadline"),
    )


def quality_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "quality_issue",
) -> AgentTaskCreate:
    """把质检、质量异常 payload 映射为统一任务。"""

    record = _payload_dict(payload)
    default_status: AgentTaskStatus = (
        "waiting_external"
        if any(token in task_type for token in ("issue", "exception", "defect"))
        else "pending"
    )
    biz_id = _source_biz_id(
        record,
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
    )
    return _build_task(
        record,
        domain="quality",
        default_task_type=task_type,
        default_source_biz_type="quality_task",
        default_role_key="quality_user",
        default_status=default_status,
        title_prefix="质量异常" if task_type == "quality_issue" else "质检任务",
        title_keys=("qualityNo", "inspectionNo", "orderNo", "requestNo", "title"),
        source_biz_id=biz_id,
        status_keys=("status", "qualityStatus", "inspectionStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "inspectBefore", "resolveBefore"),
    )


def outsource_payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    task_type: str = "outsource_exception",
) -> AgentTaskCreate:
    """把委外跟进、委外异常 payload 映射为统一任务。"""

    record = _payload_dict(payload)
    default_status: AgentTaskStatus = (
        "waiting_external" if "exception" in task_type else "pending"
    )
    biz_id = _source_biz_id(
        record,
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
    )
    return _build_task(
        record,
        domain="outsource",
        default_task_type=task_type,
        default_source_biz_type="outsource_task",
        default_role_key="outsource_manager",
        default_status=default_status,
        title_prefix="委外异常" if task_type == "outsource_exception" else "委外跟进",
        title_keys=("outsourceNo", "processOrderNo", "orderNo", "requestNo", "title"),
        source_biz_id=biz_id,
        status_keys=("status", "outsourceStatus", "exceptionStatus", "state"),
        due_keys=("dueAt", "due_at", "deadlineAt", "expectedRecoveryAt", "recoveryAt"),
    )


def normalize_business_task_status(
    value: Any,
    *,
    default: AgentTaskStatus = "pending",
) -> AgentTaskStatus:
    raw = str(value or "").strip()
    if not raw:
        return default
    normalized = raw.lower()
    mapped = _STATUS_MAP.get(normalized) or _STATUS_MAP.get(raw)
    if mapped is not None:
        return mapped
    if any(token in normalized or token in raw for token in _REJECTED_TOKENS):
        return "rejected"
    if any(token in normalized or token in raw for token in _CANCELLED_TOKENS):
        return "cancelled"
    if any(token in normalized or token in raw for token in _DONE_TOKENS):
        return "done"
    if any(token in normalized or token in raw for token in _WAITING_EXTERNAL_TOKENS):
        return "waiting_external"
    if any(token in normalized or token in raw for token in _IN_PROGRESS_TOKENS):
        return "in_progress"
    return default


def _build_task(
    record: dict[str, Any],
    *,
    domain: str,
    default_task_type: str,
    default_source_biz_type: str,
    default_role_key: str,
    default_status: AgentTaskStatus,
    title_prefix: str,
    title_keys: tuple[str, ...],
    source_biz_id: str | None,
    status_keys: tuple[str, ...],
    due_keys: tuple[str, ...],
) -> AgentTaskCreate:
    status_value = _first_non_empty(record, *status_keys)
    title_value = _first_non_empty(record, *title_keys) or source_biz_id
    summary = _first_non_empty(
        record,
        "summary",
        "description",
        "remark",
        "reason",
        "exceptionReason",
        "note",
    )
    return AgentTaskCreate(
        domain=domain,
        task_type=_first_non_empty(record, "taskType", "task_type") or default_task_type,
        source_system=_first_non_empty(record, "sourceSystem", "source_system") or "erp",
        source_biz_type=(
            _first_non_empty(record, "sourceBizType", "source_biz_type", "bizType", "biz_type")
            or default_source_biz_type
        ),
        source_biz_id=source_biz_id,
        role_key=(
            _first_non_empty(
                record,
                "roleKey",
                "role_key",
                "assigneeRoleKey",
                "ownerRoleKey",
                "approverRoleKey",
            )
            or default_role_key
        ),
        assignee_user_id=_first_non_empty(
            record,
            "assigneeUserId",
            "assignee_user_id",
            "ownerUserId",
            "owner_user_id",
            "operatorUserId",
            "approverUserId",
        ),
        assignee_partner_id=_first_non_empty(
            record,
            "assigneePartnerId",
            "assignee_partner_id",
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "processorId",
        ),
        status=normalize_business_task_status(status_value, default=default_status),
        priority=_int_or_default(_first_non_empty(record, "priority", "priorityIndex"), 0),
        title=f"{title_prefix}：{title_value}" if title_value else title_prefix,
        summary=summary,
        payload=_payload_with_domain(record, domain),
        correlation_id=_first_non_empty(record, "correlationId", "correlation_id")
        or source_biz_id,
        due_at=_first_datetime(record, *due_keys),
    )


def _payload_dict(value: Mapping[str, Any] | dict[str, Any]) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return dict(value)


def _payload_with_domain(record: dict[str, Any], domain: str) -> dict[str, Any]:
    payload = dict(record)
    if not isinstance(payload.get(domain), Mapping):
        payload[domain] = dict(record)
    return payload


def _source_biz_id(record: Mapping[str, Any], *keys: str) -> str | None:
    return _first_non_empty(record, *keys) or _first_nested_non_empty(
        record,
        ("order", "orderNo"),
        ("order", "id"),
        ("subject", "requestNo"),
        ("subject", "orderNo"),
        ("source", "bizId"),
        ("source", "id"),
    )


def _first_non_empty(source: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _first_nested_non_empty(
    source: Mapping[str, Any],
    *paths: tuple[str, str],
) -> str | None:
    for outer_key, inner_key in paths:
        outer = source.get(outer_key)
        if not isinstance(outer, Mapping):
            continue
        value = outer.get(inner_key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _first_datetime(source: Mapping[str, Any], *keys: str) -> datetime | None:
    for key in keys:
        parsed = _datetime_or_none(source.get(key))
        if parsed is not None:
            return parsed
    return None


def _datetime_or_none(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return _as_utc(value)
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = f"{raw[:-1]}+00:00"
    try:
        return _as_utc(datetime.fromisoformat(raw))
    except ValueError:
        return None


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _int_or_default(value: Any, default: int) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


__all__ = [
    "approval_payload_to_agent_task",
    "normalize_business_task_status",
    "outsource_payload_to_agent_task",
    "quality_payload_to_agent_task",
    "warehouse_payload_to_agent_task",
]
