"""采购跨角色流程追踪投影。"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Index, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.base import Base, CreatedAtMixin


class ProcurementTraceEvent(CreatedAtMixin, Base):
    """设计、采购、供应商、仓库共用的只读流程追踪事件。"""

    __tablename__ = "procurement_trace_events"
    __table_args__ = (
        Index("ux_procurement_trace_events_dedupe", "dedupe_key", unique=True),
        Index("ix_procurement_trace_events_trace_time", "trace_key", "occurred_at"),
        Index("ix_procurement_trace_events_request_no", "request_no"),
        Index("ix_procurement_trace_events_order_no", "order_no"),
        Index("ix_procurement_trace_events_part_no", "part_no"),
        Index("ix_procurement_trace_events_mold_no", "mold_no"),
        Index("ix_procurement_trace_events_design_order", "design_order_id"),
        Index("ix_procurement_trace_events_visible_roles", "visible_roles", postgresql_using="gin"),
        Index("ix_procurement_trace_events_unread_roles", "unread_roles", postgresql_using="gin"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    trace_key: Mapped[str] = mapped_column(Text, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'agent'"))
    correlation_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    stage: Mapped[str] = mapped_column(Text, nullable=False)
    status_label: Mapped[str] = mapped_column(Text, nullable=False)
    responsible_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    blocker: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_role_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    part_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    mold_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    design_order_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    visible_roles: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )
    unread_roles: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
