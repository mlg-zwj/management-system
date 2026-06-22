"""Agent workflow instance and step ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.base import Base, CreatedAtMixin, TimestampMixin

WORKFLOW_STATUS_SQL = (
    "status in ("
    "'pending',"
    "'in_progress',"
    "'waiting_external',"
    "'approved',"
    "'rejected',"
    "'done',"
    "'cancelled',"
    "'failed'"
    ")"
)


class WorkflowInstance(TimestampMixin, Base):
    """跨角色业务流程实例，后续审批和采购编排统一挂在这里。"""

    __tablename__ = "workflow_instances"
    __table_args__ = (
        CheckConstraint(WORKFLOW_STATUS_SQL, name="ck_workflow_instances_status"),
        Index(
            "ix_workflow_instances_source",
            "domain",
            "source_system",
            "source_biz_type",
            "source_biz_id",
        ),
        Index("ix_workflow_instances_status_owner", "status", "owner_role_key", "updated_at"),
        Index("ix_workflow_instances_correlation", "correlation_id"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workflow_key: Mapped[str] = mapped_column(Text, nullable=False)
    workflow_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    source_system: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'agent'"))
    source_biz_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_biz_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    current_step_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_role_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_user_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_partner_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    result: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    correlation_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WorkflowStep(TimestampMixin, Base):
    """流程中的单个角色步骤。"""

    __tablename__ = "workflow_steps"
    __table_args__ = (
        CheckConstraint(WORKFLOW_STATUS_SQL, name="ck_workflow_steps_status"),
        Index("ix_workflow_steps_instance_step", "workflow_instance_id", "step_key"),
        Index("ix_workflow_steps_status_role", "status", "role_key", "updated_at"),
        Index("ix_workflow_steps_assignee", "assignee_user_id", "assignee_partner_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workflow_instance_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("workflow_instances.id", ondelete="CASCADE"),
        nullable=False,
    )
    step_key: Mapped[str] = mapped_column(Text, nullable=False)
    step_type: Mapped[str] = mapped_column(Text, nullable=False)
    role_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    assignee_user_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    assignee_partner_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    input_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    output_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    error: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WorkflowEvent(CreatedAtMixin, Base):
    """流程事件日志，用于追溯跨角色步骤变化。"""

    __tablename__ = "workflow_events"
    __table_args__ = (
        Index("ix_workflow_events_instance_created", "workflow_instance_id", "created_at"),
        Index("ix_workflow_events_step_created", "workflow_step_id", "created_at"),
        Index("ix_workflow_events_type_created", "event_type", "created_at"),
        Index("ix_workflow_events_actor", "actor_role_key", "actor_user_id"),
        Index("ix_workflow_events_correlation", "correlation_id"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workflow_instance_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("workflow_instances.id", ondelete="CASCADE"),
        nullable=False,
    )
    workflow_step_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("workflow_steps.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_role_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    from_status: Mapped[str | None] = mapped_column(Text, nullable=True)
    to_status: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    correlation_id: Mapped[str | None] = mapped_column(Text, nullable=True)
