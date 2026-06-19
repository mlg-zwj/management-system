"""供应商订单投影到统一任务平台的 payload 适配。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any, cast

from backend.app.modules.procurement.adapters.task_projection_utils import (
    UTC,
    _as_utc,
    _bool_like,
    _dict,
    _first_datetime,
    _first_existing,
    _first_non_empty,
    _int_or_default,
    _list_dicts,
    _payload_dict,
    _stable_legacy_id,
    normalize_procurement_task_status,
)
from backend.app.platform.tasks.schemas import AgentTaskRead, AgentTaskStatus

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
    title_prefix = _supplier_title_prefix(str(lifecycle.get("stage") or ""))

    return AgentTaskRead(
        id=_first_non_empty(record, "id") or _stable_legacy_id("supplier", record),
        domain="procurement",
        task_type="supplier_order_response",
        source_system="erp",
        source_biz_type="procurement_order_supplier",
        source_biz_id=source_biz_id,
        role_key="supplier",
        assignee_user_id=_first_non_empty(record, "supplierAuthUserId", "supplier_auth_user_id"),
        assignee_partner_id=_supplier_partner_id(record=record, payload=payload, supplier=supplier),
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


def supplier_lifecycle_projection(
    *,
    record: dict[str, Any],
    payload: dict[str, Any],
    parent_order: dict[str, Any],
) -> dict[str, Any]:
    """把供应商订单状态压平成 TaskCenter 可直接消费的生命周期视图。"""

    status = str(record.get("status") or "").strip().lower()
    requires_price = _bool_like(
        _first_existing(
            record.get("requiresPrice"),
            payload.get("requiresPrice"),
            parent_order.get("requiresPrice"),
        )
    )
    shipments = _list_dicts(payload.get("shipments")) or _list_dicts(record.get("shipments"))
    latest_shipment = _dict(payload.get("lastShipment")) or (shipments[0] if shipments else {})
    exceptions = _list_dicts(payload.get("exceptions")) or _list_dicts(record.get("exceptions"))
    latest_exception = _dict(payload.get("latestException")) or (
        exceptions[0] if exceptions else {}
    )
    closed_reason = str(record.get("closedReason") or payload.get("closedReason") or "").lower()

    stage = "acceptance_pending"
    label = "待供应商接单"
    action_kind = "respond_order"
    agent_status = normalize_procurement_task_status(status)

    if status == "published" and requires_price:
        stage = "quote_pending"
        label = "待供应商报价"
        action_kind = "submit_quote"
    elif "timeout" in status or "timeout" in closed_reason:
        stage = "quote_timeout" if requires_price else "acceptance_timeout"
        label = "供应商超时，待后端决策"
        action_kind = "handle_timeout"
        agent_status = "waiting_external"
    elif status in {"quoted", "quote_submitted_to_erp", "submitted_to_erp"}:
        stage = "quoted"
        label = "已报价，待采购/ERP确认"
        action_kind = "wait_quote_award"
        agent_status = "waiting_external"
    elif status in {"accepted", "awaiting_supplier_acceptance"}:
        stage = "accepted"
        label = "已接单，待发货"
        action_kind = "record_shipment"
        agent_status = "in_progress"
    elif (
        status in {"delivery_created", "shipment_created", "shipping", "arrival_pending"}
        or shipments
    ):
        stage = "shipping"
        label = "已发货，待仓库到货确认"
        action_kind = "track_delivery"
        agent_status = "in_progress"
    elif status in {"exception_reported", "followup_exception"} or latest_exception:
        stage = "exception"
        label = "供应商已报异常，待处理"
        action_kind = "handle_exception"
        agent_status = "waiting_external"
    elif status in {"rejected", "supplier_rejected_pending_backend_decision"}:
        stage = "rejected"
        label = "供应商已拒单，待后端决策"
        action_kind = "handle_rejection"
        agent_status = "waiting_external" if "pending_backend_decision" in status else "rejected"
    elif status in _DONE_STATUSES:
        stage = "closed"
        label = "供应商任务已结束"
        action_kind = "view_result"
        agent_status = "done"
    elif status in _CANCELLED_STATUSES:
        stage = "cancelled"
        label = "供应商任务已取消"
        action_kind = "view_result"
        agent_status = "cancelled"

    return {
        "status": status or "pending",
        "stage": stage,
        "stageLabel": label,
        "statusLabel": label,
        "actionKind": action_kind,
        "requiresPrice": requires_price,
        "agentStatus": agent_status,
        "shipmentCount": len(shipments),
        "latestShipment": latest_shipment or None,
        "latestException": latest_exception or None,
    }


def _supplier_title_prefix(stage: str) -> str:
    if stage.startswith("quote"):
        return "供应商报价"
    if stage == "shipping":
        return "供应商发货"
    if stage == "exception":
        return "供应商异常"
    if stage == "accepted":
        return "供应商履约"
    return "供应商订单响应"


def _supplier_partner_id(
    *,
    record: dict[str, Any],
    payload: dict[str, Any],
    supplier: dict[str, Any],
) -> str | None:
    return (
        _first_non_empty(record, "erpPartnerId", "externalSupplierId", "supplierExternalId")
        or _first_non_empty(payload, "erpPartnerId", "externalSupplierId", "supplierExternalId")
        or _first_non_empty(supplier, "erpPartnerId", "externalSupplierId", "partnerId")
        or _first_non_empty(payload, "partnerId", "partner_id")
        or _first_non_empty(record, "partnerId", "partner_id")
        or _first_non_empty(supplier, "supplierId")
        or _first_non_empty(payload, "supplierId", "supplier_id")
        or _first_non_empty(record, "supplierId", "supplier_id")
    )
