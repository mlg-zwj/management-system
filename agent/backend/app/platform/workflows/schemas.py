"""统一流程平台的 API schema。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

WorkflowStatus = Literal[
    "pending",
    "in_progress",
    "waiting_external",
    "approved",
    "rejected",
    "done",
    "cancelled",
    "failed",
]

VALID_WORKFLOW_STATUSES: tuple[str, ...] = (
    "pending",
    "in_progress",
    "waiting_external",
    "approved",
    "rejected",
    "done",
    "cancelled",
    "failed",
)

TERMINAL_WORKFLOW_STATUSES: tuple[str, ...] = (
    "approved",
    "rejected",
    "done",
    "cancelled",
    "failed",
)


class WorkflowStepCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_key: str
    step_type: str
    role_key: str | None = None
    assignee_user_id: str | None = None
    assignee_partner_id: str | None = None
    status: WorkflowStatus = "pending"
    input_payload: dict[str, Any] = Field(default_factory=dict)
    output_payload: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] = Field(default_factory=dict)


class WorkflowInstanceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_key: str
    workflow_version: str | None = None
    domain: str
    source_system: str = "agent"
    source_biz_type: str | None = None
    source_biz_id: str | None = None
    status: WorkflowStatus = "pending"
    current_step_key: str | None = None
    owner_role_key: str | None = None
    owner_user_id: str | None = None
    owner_partner_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None
    steps: list[WorkflowStepCreate] = Field(default_factory=list)


class WorkflowStepRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workflow_instance_id: str
    step_key: str
    step_type: str
    role_key: str | None
    assignee_user_id: str | None
    assignee_partner_id: str | None
    status: WorkflowStatus
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    error: dict[str, Any]
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class WorkflowInstanceSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workflow_key: str
    workflow_version: str | None
    domain: str
    source_system: str
    source_biz_type: str | None
    source_biz_id: str | None
    status: WorkflowStatus
    current_step_key: str | None
    owner_role_key: str | None
    owner_user_id: str | None
    owner_partner_id: str | None
    payload: dict[str, Any]
    result: dict[str, Any]
    correlation_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class WorkflowInstanceRead(WorkflowInstanceSummaryRead):
    steps: list[WorkflowStepRead] = Field(default_factory=list)


class WorkflowStepTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: WorkflowStatus
    output_payload: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] = Field(default_factory=dict)
    instance_status: WorkflowStatus | None = None
    current_step_key: str | None = None


class WorkflowEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: str
    workflow_step_id: str | None = None
    from_status: WorkflowStatus | None = None
    to_status: WorkflowStatus | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None


class WorkflowEventRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workflow_instance_id: str
    workflow_step_id: str | None
    event_type: str
    actor_role_key: str | None
    actor_user_id: str | None
    from_status: WorkflowStatus | None
    to_status: WorkflowStatus | None
    payload: dict[str, Any]
    correlation_id: str | None
    created_at: datetime
