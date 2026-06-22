"""统一任务平台的通用 payload 投影工具。"""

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
    "awaiting": "pending",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "closed": "done",
    "completed": "done",
    "confirmed": "done",
    "done": "done",
    "failed": "cancelled",
    "in_progress": "in_progress",
    "pending": "pending",
    "processing": "in_progress",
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

_WAITING_EXTERNAL_TOKENS = ("exception", "hold", "timeout", "waiting_external", "异常", "超时")
_IN_PROGRESS_TOKENS = ("processing", "in_progress", "reviewing", "shipping", "处理中")
_DONE_TOKENS = ("done", "closed", "completed", "resolved", "已完成", "已关闭")
_REJECTED_TOKENS = ("rejected", "denied", "驳回", "拒绝")
_CANCELLED_TOKENS = ("cancelled", "canceled", "void", "取消")


def payload_to_agent_task(
    payload: Mapping[str, Any] | dict[str, Any],
    *,
    domain: str,
    default_task_type: str,
    default_source_biz_type: str,
    default_role_key: str,
    default_status: AgentTaskStatus,
    title_prefix: str,
    title_keys: tuple[str, ...],
    source_biz_id_keys: tuple[str, ...],
    status_keys: tuple[str, ...],
    due_keys: tuple[str, ...],
    status_map: Mapping[str, AgentTaskStatus] | None = None,
    task_type: str | None = None,
) -> AgentTaskCreate:
    record = _payload_dict(payload)
    source_biz_id = _source_biz_id(record, *source_biz_id_keys)
    status_value = first_non_empty(record, *status_keys)
    title_value = first_non_empty(record, *title_keys) or source_biz_id
    summary = first_non_empty(record, "summary", "description", "remark", "reason", "exceptionReason", "note")
    return AgentTaskCreate(
        domain=domain,
        task_type=first_non_empty(record, "taskType", "task_type") or task_type or default_task_type,
        source_system=first_non_empty(record, "sourceSystem", "source_system") or "erp",
        source_biz_type=(
            first_non_empty(record, "sourceBizType", "source_biz_type", "bizType", "biz_type")
            or default_source_biz_type
        ),
        source_biz_id=source_biz_id,
        role_key=(
            first_non_empty(record, "roleKey", "role_key", "assigneeRoleKey", "ownerRoleKey", "approverRoleKey")
            or default_role_key
        ),
        assignee_user_id=first_non_empty(
            record,
            "assigneeUserId",
            "assignee_user_id",
            "ownerUserId",
            "owner_user_id",
            "operatorUserId",
            "approverUserId",
        ),
        assignee_partner_id=first_non_empty(
            record,
            "assigneePartnerId",
            "assignee_partner_id",
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "processorId",
        ),
        status=normalize_task_status(status_value, default=default_status, status_map=status_map),
        priority=int_or_default(first_non_empty(record, "priority", "priorityIndex"), 0),
        title=f"{title_prefix}：{title_value}" if title_value else title_prefix,
        summary=summary,
        payload=payload_with_domain(record, domain),
        correlation_id=first_non_empty(record, "correlationId", "correlation_id") or source_biz_id,
        due_at=first_datetime(record, *due_keys),
    )


def normalize_task_status(
    value: Any,
    *,
    default: AgentTaskStatus = "pending",
    status_map: Mapping[str, AgentTaskStatus] | None = None,
) -> AgentTaskStatus:
    raw = str(value or "").strip()
    if not raw:
        return default
    normalized = raw.lower()
    mapped = (status_map or {}).get(normalized) or (status_map or {}).get(raw)
    mapped = mapped or _STATUS_MAP.get(normalized) or _STATUS_MAP.get(raw)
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


def payload_with_domain(record: dict[str, Any], domain: str) -> dict[str, Any]:
    payload = dict(record)
    if not isinstance(payload.get(domain), Mapping):
        payload[domain] = dict(record)
    return payload


def first_non_empty(source: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def first_datetime(source: Mapping[str, Any], *keys: str) -> datetime | None:
    for key in keys:
        parsed = datetime_or_none(source.get(key))
        if parsed is not None:
            return parsed
    return None


def datetime_or_none(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return as_utc(value)
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = f"{raw[:-1]}+00:00"
    try:
        return as_utc(datetime.fromisoformat(raw))
    except ValueError:
        return None


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def int_or_default(value: Any, default: int) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def _payload_dict(value: Mapping[str, Any] | dict[str, Any]) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return dict(value)


def _source_biz_id(record: Mapping[str, Any], *keys: str) -> str | None:
    return first_non_empty(record, *keys) or _first_nested_non_empty(
        record,
        ("order", "orderNo"),
        ("order", "id"),
        ("subject", "requestNo"),
        ("subject", "orderNo"),
        ("source", "bizId"),
        ("source", "id"),
    )


def _first_nested_non_empty(source: Mapping[str, Any], *paths: tuple[str, str]) -> str | None:
    for outer_key, inner_key in paths:
        outer = source.get(outer_key)
        if not isinstance(outer, Mapping):
            continue
        value = outer.get(inner_key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None
