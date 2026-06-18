"""Agent 统一任务和任务事件 ORM 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.base import Base, CreatedAtMixin, TimestampMixin

TASK_STATUS_SQL = (
    "status in ("
    "'pending',"
    "'in_progress',"
    "'waiting_external',"
    "'approved',"
    "'rejected',"
    "'done',"
    "'cancelled'"
    ")"
)


class AgentTask(TimestampMixin, Base):
    """跨角色、跨业务模块共享的任务投影。"""

    __tablename__ = "agent_tasks"
    __table_args__ = (
        CheckConstraint(TASK_STATUS_SQL, name="ck_agent_tasks_status"),
        Index("ix_agent_tasks_role_status", "role_key", "status", "updated_at"),
        Index("ix_agent_tasks_assignee_user", "assignee_user_id", "status"),
        Index("ix_agent_tasks_assignee_partner", "assignee_partner_id", "status"),
        Index("ix_agent_tasks_source", "source_system", "source_biz_type", "source_biz_id"),
        Index(
            "ux_agent_tasks_source_identity",
            "domain",
            "task_type",
            "role_key",
            "source_system",
            "source_biz_type",
            "source_biz_id",
            unique=True,
            postgresql_where=text("source_biz_type IS NOT NULL AND source_biz_id IS NOT NULL"),
        ),
        Index("ix_agent_tasks_domain_type", "domain", "task_type", "status"),
        Index("ix_agent_tasks_correlation", "correlation_id"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    task_type: Mapped[str] = mapped_column(Text, nullable=False)
    source_system: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'agent'"))
    source_biz_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_biz_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    role_key: Mapped[str] = mapped_column(Text, nullable=False)
    assignee_user_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    assignee_partner_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    correlation_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentTaskEvent(CreatedAtMixin, Base):
    """统一任务事件日志。"""

    __tablename__ = "agent_task_events"
    __table_args__ = (
        Index("ix_agent_task_events_task_created", "task_id", "created_at"),
        Index("ix_agent_task_events_type_created", "event_type", "created_at"),
        Index("ix_agent_task_events_actor", "actor_role_key", "actor_user_id"),
        Index("ix_agent_task_events_correlation", "correlation_id"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    task_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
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
