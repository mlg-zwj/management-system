"""采购人员工作台流程状态契约。"""

from __future__ import annotations

from enum import Enum
from typing import Any


class BuyerFlowStatus(str, Enum):
    PENDING_SPLIT = "pending_split"
    PENDING_INQUIRY = "pending_inquiry"
    INQUIRY_PUBLISHED = "inquiry_published"
    PENDING_ORDER = "pending_order"
    FOLLOWUP_PENDING = "followup_pending"
    FOLLOWUP_ACTIVE = "followup_active"
    EXCEPTION_PENDING = "exception_pending"
    ROUTE_RESOLVED = "route_resolved"
    COMPLETED = "completed"
    INBOUND_COMPLETED = "inbound_completed"
    CANCELLED = "cancelled"


BUYER_VISIBLE_STATUSES = frozenset(
    {
        BuyerFlowStatus.PENDING_SPLIT.value,
        BuyerFlowStatus.PENDING_INQUIRY.value,
        BuyerFlowStatus.INQUIRY_PUBLISHED.value,
        BuyerFlowStatus.PENDING_ORDER.value,
        BuyerFlowStatus.FOLLOWUP_PENDING.value,
        BuyerFlowStatus.FOLLOWUP_ACTIVE.value,
        BuyerFlowStatus.EXCEPTION_PENDING.value,
    }
)

BUYER_TERMINAL_STATUSES = frozenset(
    {
        BuyerFlowStatus.ROUTE_RESOLVED.value,
        BuyerFlowStatus.COMPLETED.value,
        BuyerFlowStatus.INBOUND_COMPLETED.value,
        BuyerFlowStatus.CANCELLED.value,
    }
)

BUYER_TASK_IDENTITY_FIELDS = (
    "requestNo",
    "orderNo",
    "externalRequestId",
    "externalOrderId",
    "requestKey",
)


def buyer_task_status(task: dict[str, Any]) -> str:
    status = task.get("status")
    if status in (None, ""):
        return BuyerFlowStatus.PENDING_SPLIT.value
    return str(status)


def buyer_task_has_identity(task: dict[str, Any]) -> bool:
    return any(_non_empty_string(task.get(key)) for key in BUYER_TASK_IDENTITY_FIELDS)


def is_buyer_visible_task(task: dict[str, Any]) -> bool:
    return buyer_task_status(task) in BUYER_VISIBLE_STATUSES and buyer_task_has_identity(task)


def is_buyer_terminal_task(task: dict[str, Any]) -> bool:
    return buyer_task_status(task) in BUYER_TERMINAL_STATUSES


def _non_empty_string(value: Any) -> bool:
    return value is not None and str(value).strip() != ""
