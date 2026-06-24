"""采购员旧任务投影到统一任务平台的 payload 适配。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any

from backend.app.modules.procurement.adapters.task_projection_utils import (
    UTC,
    _as_utc,
    _first_datetime,
    _first_non_empty,
    _int_or_default,
    _payload_dict,
    _stable_legacy_id,
    normalize_procurement_task_status,
)
from backend.app.platform.tasks.schemas import AgentTaskRead


def buyer_procurement_task_to_agent_task(
    task: Mapping[str, Any] | dict[str, Any],
    *,
    now: datetime | None = None,
) -> AgentTaskRead:
    """把 buyer_procurement_tasks 中的单条旧任务映射为 AgentTaskRead。"""

    record = _payload_dict(task)
    fallback_now = _as_utc(now or datetime.now(UTC))
    source_biz_id = _first_non_empty(
        record,
        "requestKey",
        "externalRequestId",
        "requestNo",
        "orderNo",
        "externalOrderId",
        "id",
    )
    created_at = _first_datetime(
        fallback_now,
        record,
        "createdAt",
        "created_at",
        "publishedAt",
        "published_at",
    )
    updated_at = _first_datetime(
        created_at,
        record,
        "updatedAt",
        "updated_at",
        "publishedAt",
        "published_at",
    )
    title_key = (
        _first_non_empty(record, "orderNo", "requestNo")
        or _readable_procurement_business_key(_first_non_empty(record, "requestKey"))
    )
    status = str(record.get("status") or "").strip()
    title_prefix = "采购待决策" if status == "pending_order" else "采购待拆单"

    return AgentTaskRead(
        id=_first_non_empty(record, "id") or _stable_legacy_id("buyer", record),
        domain="procurement",
        task_type="procurement_intake",
        source_system="erp",
        source_biz_type="buyer_procurement_task",
        source_biz_id=source_biz_id,
        role_key="purchase_user",
        assignee_user_id=_first_non_empty(record, "assignedBuyerUserId", "buyerUserId"),
        assignee_partner_id=None,
        status=normalize_procurement_task_status(record.get("status")),
        priority=_int_or_default(record.get("priority"), 0),
        title=f"{title_prefix}：{title_key}" if title_key else f"{title_prefix}任务",
        summary=None,
        payload=record,
        version=_int_or_default(record.get("version"), 1),
        correlation_id=_first_non_empty(record, "correlationId", "requestKey") or source_biz_id,
        due_at=_first_datetime(None, record, "dueAt", "due_at", "deadlineAt", "quoteExpiresAt"),
        created_at=created_at,
        updated_at=updated_at,
    )


def buyer_procurement_tasks_to_agent_tasks(
    tasks: Iterable[Mapping[str, Any]],
    *,
    now: datetime | None = None,
) -> list[AgentTaskRead]:
    return [
        buyer_procurement_task_to_agent_task(task, now=now)
        for task in tasks
        if isinstance(task, Mapping)
    ]


def _readable_procurement_business_key(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    lower_text = text.lower()
    if lower_text.startswith("purchase-approval:"):
        return None
    approved_prefix = "purchase-approved:"
    if lower_text.startswith(approved_prefix):
        request_no = text[len(approved_prefix) :].strip()
        return request_no if request_no.upper().startswith(("PR", "PO")) else None
    if ":" in text or text.isdigit():
        return None
    return text
