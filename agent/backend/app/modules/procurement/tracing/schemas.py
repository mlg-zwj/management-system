"""采购流程追踪 API schema。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProcurementTraceEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_key: str
    dedupe_key: str
    event_type: str
    source: str = "agent"
    correlation_id: str | None = None
    stage: str
    status_label: str
    responsible_role: str | None = None
    blocker: str | None = None
    next_action: str | None = None
    actor_role_key: str | None = None
    actor_user_id: str | None = None
    request_no: str | None = None
    order_no: str | None = None
    part_no: str | None = None
    mold_no: str | None = None
    design_order_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    visible_roles: list[str] = Field(default_factory=list)
    unread_roles: list[str] = Field(default_factory=list)
    occurred_at: datetime


class ProcurementTraceEventRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    trace_key: str
    event_type: str
    source: str
    correlation_id: str | None
    stage: str
    status_label: str
    responsible_role: str | None
    blocker: str | None
    next_action: str | None
    actor_role_key: str | None
    actor_user_id: str | None
    request_no: str | None
    order_no: str | None
    part_no: str | None
    mold_no: str | None
    design_order_id: str | None
    payload: dict[str, Any]
    visible_roles: list[str]
    unread_roles: list[str]
    occurred_at: datetime
    created_at: datetime


class ProcurementTraceRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_key: str
    current_stage: str
    current_status_label: str
    responsible_role: str | None
    blocker: str | None
    next_action: str | None
    unread_count: int
    identifiers: dict[str, str | None]
    events: list[ProcurementTraceEventRead]


class ProcurementTraceSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_count: int
    unread_count: int
    latest_occurred_at: datetime | None = None


class ProcurementTraceReadReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_key: str | None = None
    cleared_count: int
