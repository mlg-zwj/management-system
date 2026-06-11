"""采购订单批量发布及供应商异常的 ORM 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.models.base import Base, TimestampMixin


class ProcurementPurchaseOrder(TimestampMixin, Base):
    __tablename__ = "procurement_purchase_orders"
    __table_args__ = (
        Index("ix_procurement_purchase_orders_buyer_created", "buyer_user_id", "created_at"),
        Index("ix_procurement_purchase_orders_status_created", "status", "created_at"),
        Index("ix_procurement_purchase_orders_order_no", "order_no"),
        Index(
            "ix_procurement_purchase_orders_request_key",
            "request_key",
            unique=True,
            postgresql_where=text("request_key IS NOT NULL"),
        ),
        Index("ix_procurement_purchase_orders_external_order", "external_order_id"),
        Index("ix_procurement_purchase_orders_stage_status", "business_stage", "status"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    source_session_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("agent_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    buyer_user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    request_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_order_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_no: Mapped[str] = mapped_column(Text, nullable=False)
    request_no: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_status: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_stage: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'quote'"),
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'published'"))
    source_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_filename: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quote_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProcurementOrderSupplier(TimestampMixin, Base):
    __tablename__ = "procurement_order_suppliers"
    __table_args__ = (
        Index("ix_procurement_order_suppliers_order", "purchase_order_id"),
        Index("ix_procurement_order_suppliers_auth_status", "supplier_auth_user_id", "status"),
        Index("ix_procurement_order_suppliers_supplier_status", "supplier_code", "status"),
        Index("ix_procurement_order_suppliers_deadline", "status", "deadline_at"),
        Index("ix_procurement_order_suppliers_priority", "purchase_order_id", "priority_index"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    purchase_order_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("procurement_purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    supplier_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("procurement_suppliers.id", ondelete="CASCADE"),
        nullable=False,
    )
    supplier_auth_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    supplier_code: Mapped[str] = mapped_column(Text, nullable=False)
    supplier_name: Mapped[str] = mapped_column(Text, nullable=False)
    priority_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'published'"))
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    reply: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProcurementOrderException(TimestampMixin, Base):
    __tablename__ = "procurement_order_exceptions"
    __table_args__ = (
        Index("ix_procurement_order_exceptions_assignment", "order_supplier_id", "created_at"),
        Index("ix_procurement_order_exceptions_supplier", "supplier_auth_user_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    order_supplier_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("procurement_order_suppliers.id", ondelete="CASCADE"),
        nullable=False,
    )
    supplier_auth_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    exception_type: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'delay'"),
    )
    part_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requested_delivery_date: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra_days: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'submitted'"))
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )


class ExternalCallbackOutbox(TimestampMixin, Base):
    __tablename__ = "external_callback_outbox"
    __table_args__ = (
        Index("ix_external_callback_outbox_status_due", "status", "next_attempt_at"),
        Index("ix_external_callback_outbox_aggregate", "aggregate_type", "aggregate_id"),
        Index("ix_external_callback_outbox_event", "event_type", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    aggregate_type: Mapped[str] = mapped_column(Text, nullable=False)
    aggregate_id: Mapped[str] = mapped_column(Text, nullable=False)
    callback_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProcurementFollowupTask(TimestampMixin, Base):
    __tablename__ = "procurement_followup_tasks"
    __table_args__ = (
        Index("ix_procurement_followup_tasks_status_due", "status", "due_at"),
        Index("ix_procurement_followup_tasks_order_supplier", "order_supplier_id"),
        Index("ix_procurement_followup_tasks_purchase_order", "purchase_order_id"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    purchase_order_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("procurement_purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    order_supplier_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("procurement_order_suppliers.id", ondelete="CASCADE"),
        nullable=False,
    )
    supplier_auth_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    external_order_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    delivery_date: Mapped[str | None] = mapped_column(Text, nullable=True)
    cadence_hours: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("24"))
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    next_poll_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
