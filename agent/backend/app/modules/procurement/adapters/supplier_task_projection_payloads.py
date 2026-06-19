"""供应商订单投影到统一任务平台的 payload 适配。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any, cast

from backend.app.modules.procurement.adapters.supplier_task_lifecycle_projection import (
    supplier_lifecycle_projection,
    supplier_partner_id,
    supplier_title_prefix,
)
from backend.app.modules.procurement.adapters.task_projection_utils import (
    UTC,
    _as_utc,
    _dict,
    _first_datetime,
    _first_non_empty,
    _int_or_default,
    _payload_dict,
    _stable_legacy_id,
)
from backend.app.platform.tasks.schemas import AgentTaskRead, AgentTaskStatus


def supplier_order_to_agent_task(
    order: Mapping[str, Any] | dict[str, Any],
    *,
    now: datetime | None = None,
) -> AgentTaskRead:
    """把供应商 order/assignment dict 映射为 AgentTaskRead。"""

    record = _payload_dict(order)
    payload = _dict(record.get("payload"))
    parent_order = _dict(record.get("order"))
    supplier = _dict(payload.get("supplier"))
    fallback_now = _as_utc(now or datetime.now(UTC))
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
        "repliedAt",
        "submittedAt",
        "publishedAt",
    )
    source_biz_id = (
        _first_non_empty(payload, "requestKey", "externalOrderId", "orderNo", "requestNo")
        or _first_non_empty(parent_order, "requestKey", "externalOrderId", "orderNo", "requestNo")
        or _first_non_empty(
            record,
            "purchaseOrderId",
            "externalOrderId",
            "orderNo",
            "requestNo",
            "id",
        )
    )
    order_no = (
        _first_non_empty(payload, "orderNo", "requestNo")
        or _first_non_empty(parent_order, "orderNo", "requestNo")
        or source_biz_id
    )
    lifecycle = supplier_lifecycle_projection(
        record=record,
        payload=payload,
        parent_order=parent_order,
    )
    title_prefix = supplier_title_prefix(str(lifecycle.get("stage") or ""))

    return AgentTaskRead(
        id=_first_non_empty(record, "id") or _stable_legacy_id("supplier", record),
        domain="procurement",
        task_type="supplier_order_response",
        source_system="erp",
        source_biz_type="procurement_order_supplier",
        source_biz_id=source_biz_id,
        role_key="supplier",
        assignee_user_id=_first_non_empty(record, "supplierAuthUserId", "supplier_auth_user_id"),
        assignee_partner_id=supplier_partner_id(record=record, payload=payload, supplier=supplier),
        status=cast(AgentTaskStatus, lifecycle["agentStatus"]),
        priority=_int_or_default(record.get("priorityIndex") or record.get("priority"), 0),
        title=f"{title_prefix}：{order_no}" if order_no else title_prefix,
        summary=str(lifecycle["statusLabel"]),
        payload={**record, "lifecycle": lifecycle},
        version=_int_or_default(record.get("version"), 1),
        correlation_id=_first_non_empty(payload, "requestKey") or source_biz_id,
        due_at=_first_datetime(
            None,
            record,
            "deadlineAt",
            "deadline_at",
            "dueAt",
            "due_at",
            "quoteExpiresAt",
        ),
        created_at=created_at,
        updated_at=updated_at,
    )


def supplier_orders_to_agent_tasks(
    orders: Iterable[Mapping[str, Any]],
    *,
    now: datetime | None = None,
) -> list[AgentTaskRead]:
    return [
        supplier_order_to_agent_task(order, now=now)
        for order in orders
        if isinstance(order, Mapping)
    ]
