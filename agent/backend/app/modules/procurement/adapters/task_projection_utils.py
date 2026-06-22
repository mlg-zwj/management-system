"""采购统一任务投影共享状态、时间和稳定 ID 工具。"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any, cast

from backend.app.platform.tasks.schemas import AgentTaskStatus

UTC = timezone.utc

_WAITING_EXTERNAL_STATUSES = {
    "awaiting_backend_order",
    "awaiting_supplier_acceptance",
    "exception_reported",
    "followup_exception",
    "quote_collecting",
    "quote_rejected_pending_backend_decision",
    "quote_submitted_to_erp",
    "quote_timeout_pending_backend_decision",
    "quoted",
    "submitted_to_erp",
    "supplier_rejected_pending_backend_decision",
    "supplier_timeout_pending_backend_decision",
    "timeout_pending_backend_decision",
    "waiting_backend",
    "waiting_external",
    "waiting_erp",
}

_IN_PROGRESS_STATUSES = {
    "accepted",
    "active",
    "arrival_pending",
    "delivery_created",
    "followup_due",
    "in_progress",
    "processing",
    "shipment_created",
    "shipping",
}

_DONE_STATUSES = {
    "arrival_confirmed",
    "closed",
    "completed",
    "delivered",
    "done",
    "ordered",
    "route_resolved",
    "submitted",
}

_CANCELLED_STATUSES = {
    "cancelled",
    "canceled",
    "expired",
    "no_supplier_accepted",
}


def normalize_procurement_task_status(value: Any) -> AgentTaskStatus:
    normalized = str(value or "").strip().lower()
    if not normalized:
        return "pending"
    if normalized in {"pending", "pending_split", "published", "queued"}:
        return "pending"
    if normalized in _IN_PROGRESS_STATUSES:
        return "in_progress"
    if normalized in _WAITING_EXTERNAL_STATUSES:
        return "waiting_external"
    if normalized in {"approved"}:
        return "approved"
    if normalized in {"rejected"}:
        return "rejected"
    if normalized in _DONE_STATUSES:
        return "done"
    if normalized in _CANCELLED_STATUSES:
        return "cancelled"
    return cast(AgentTaskStatus, "pending")


def _payload_dict(value: Mapping[str, Any] | dict[str, Any]) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return dict(value)


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_existing(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def _bool_like(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "是"}


def _first_non_empty(source: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _first_datetime(
    default: datetime | None,
    source: Mapping[str, Any],
    *keys: str,
) -> datetime | None:
    for key in keys:
        parsed = _datetime_or_none(source.get(key))
        if parsed is not None:
            return parsed
    return default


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


def _stable_legacy_id(prefix: str, payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"legacy-procurement-{prefix}:{digest}"
