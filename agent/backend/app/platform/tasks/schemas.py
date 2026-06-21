"""统一任务平台的 API schema。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

AgentTaskStatus = Literal[
    "pending",
    "in_progress",
    "waiting_external",
    "approved",
    "rejected",
    "done",
    "cancelled",
]

VALID_TASK_STATUSES: tuple[str, ...] = (
    "pending",
    "in_progress",
    "waiting_external",
    "approved",
    "rejected",
    "done",
    "cancelled",
)


class AgentTaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str
    task_type: str
    source_system: str = "agent"
    source_biz_type: str | None = None
    source_biz_id: str | None = None
    role_key: str
    assignee_user_id: str | None = None
    assignee_partner_id: str | None = None
    status: AgentTaskStatus = "pending"
    priority: int = 0
    title: str
    summary: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None
    due_at: datetime | None = None


class AgentTaskRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    domain: str
    task_type: str
    source_system: str
    source_biz_type: str | None
    source_biz_id: str | None
    role_key: str
    assignee_user_id: str | None
    assignee_partner_id: str | None
    status: AgentTaskStatus
    priority: int
    title: str
    summary: str | None
    payload: dict[str, Any]
    version: int
    correlation_id: str | None
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AgentTaskEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: str
    actor_role_key: str | None = None
    actor_user_id: str | None = None
    from_status: AgentTaskStatus | None = None
    to_status: AgentTaskStatus | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None


class AgentTaskEventRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    task_id: str
    event_type: str
    actor_role_key: str | None
    actor_user_id: str | None
    from_status: AgentTaskStatus | None
    to_status: AgentTaskStatus | None
    payload: dict[str, Any]
    correlation_id: str | None
    created_at: datetime


class AgentTaskTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AgentTaskStatus
    event_type: str = "task.status_changed"
    expected_version: int | None = None
    actor_role_key: str | None = None
    actor_user_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None

