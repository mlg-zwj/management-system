"""Add external procurement callbacks and followup tasks.

Revision ID: 0005_proc_callbacks
Revises: 0004_procurement_supplier_orders
Create Date: 2026-06-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_proc_callbacks"
down_revision: str | None = "0004_procurement_supplier_orders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("procurement_purchase_orders", sa.Column("request_key", sa.Text(), nullable=True))
    op.add_column(
        "procurement_purchase_orders",
        sa.Column("external_order_id", sa.Text(), nullable=True),
    )
    op.add_column(
        "procurement_purchase_orders",
        sa.Column(
            "business_stage",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'quote'"),
        ),
    )
    op.add_column(
        "procurement_purchase_orders",
        sa.Column("quote_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_purchase_orders",
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_purchase_orders",
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_purchase_orders",
        sa.Column("closed_reason", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_procurement_purchase_orders_request_key",
        "procurement_purchase_orders",
        ["request_key"],
        unique=True,
        postgresql_where=sa.text("request_key IS NOT NULL"),
    )
    op.create_index(
        "ix_procurement_purchase_orders_external_order",
        "procurement_purchase_orders",
        ["external_order_id"],
    )
    op.create_index(
        "ix_procurement_purchase_orders_stage_status",
        "procurement_purchase_orders",
        ["business_stage", "status"],
    )

    op.add_column(
        "procurement_order_suppliers",
        sa.Column("priority_index", sa.Integer(), nullable=True),
    )
    op.add_column(
        "procurement_order_suppliers",
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_order_suppliers",
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_order_suppliers",
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "procurement_order_suppliers",
        sa.Column("closed_reason", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_procurement_order_suppliers_deadline",
        "procurement_order_suppliers",
        ["status", "deadline_at"],
    )
    op.create_index(
        "ix_procurement_order_suppliers_priority",
        "procurement_order_suppliers",
        ["purchase_order_id", "priority_index"],
    )

    op.create_table(
        "external_callback_outbox",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("aggregate_type", sa.Text(), nullable=False),
        sa.Column("aggregate_id", sa.Text(), nullable=False),
        sa.Column("callback_path", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_external_callback_outbox_status_due",
        "external_callback_outbox",
        ["status", "next_attempt_at"],
    )
    op.create_index(
        "ix_external_callback_outbox_aggregate",
        "external_callback_outbox",
        ["aggregate_type", "aggregate_id"],
    )
    op.create_index(
        "ix_external_callback_outbox_event",
        "external_callback_outbox",
        ["event_type", "created_at"],
    )

    op.create_table(
        "procurement_followup_tasks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("purchase_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_supplier_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("supplier_auth_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("external_order_id", sa.Text(), nullable=True),
        sa.Column("delivery_date", sa.Text(), nullable=True),
        sa.Column("cadence_hours", sa.Integer(), nullable=False, server_default=sa.text("24")),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_poll_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["purchase_order_id"],
            ["procurement_purchase_orders.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["order_supplier_id"],
            ["procurement_order_suppliers.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_procurement_followup_tasks_status_due",
        "procurement_followup_tasks",
        ["status", "due_at"],
    )
    op.create_index(
        "ix_procurement_followup_tasks_order_supplier",
        "procurement_followup_tasks",
        ["order_supplier_id"],
    )
    op.create_index(
        "ix_procurement_followup_tasks_purchase_order",
        "procurement_followup_tasks",
        ["purchase_order_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_procurement_followup_tasks_purchase_order",
        table_name="procurement_followup_tasks",
    )
    op.drop_index(
        "ix_procurement_followup_tasks_order_supplier",
        table_name="procurement_followup_tasks",
    )
    op.drop_index(
        "ix_procurement_followup_tasks_status_due",
        table_name="procurement_followup_tasks",
    )
    op.drop_table("procurement_followup_tasks")

    op.drop_index("ix_external_callback_outbox_event", table_name="external_callback_outbox")
    op.drop_index("ix_external_callback_outbox_aggregate", table_name="external_callback_outbox")
    op.drop_index("ix_external_callback_outbox_status_due", table_name="external_callback_outbox")
    op.drop_table("external_callback_outbox")

    op.drop_index(
        "ix_procurement_order_suppliers_priority",
        table_name="procurement_order_suppliers",
    )
    op.drop_index(
        "ix_procurement_order_suppliers_deadline",
        table_name="procurement_order_suppliers",
    )
    op.drop_column("procurement_order_suppliers", "closed_reason")
    op.drop_column("procurement_order_suppliers", "closed_at")
    op.drop_column("procurement_order_suppliers", "submitted_at")
    op.drop_column("procurement_order_suppliers", "deadline_at")
    op.drop_column("procurement_order_suppliers", "priority_index")

    op.drop_index(
        "ix_procurement_purchase_orders_stage_status",
        table_name="procurement_purchase_orders",
    )
    op.drop_index(
        "ix_procurement_purchase_orders_external_order",
        table_name="procurement_purchase_orders",
    )
    op.drop_index(
        "ix_procurement_purchase_orders_request_key",
        table_name="procurement_purchase_orders",
    )
    op.drop_column("procurement_purchase_orders", "closed_reason")
    op.drop_column("procurement_purchase_orders", "closed_at")
    op.drop_column("procurement_purchase_orders", "submitted_at")
    op.drop_column("procurement_purchase_orders", "quote_expires_at")
    op.drop_column("procurement_purchase_orders", "business_stage")
    op.drop_column("procurement_purchase_orders", "external_order_id")
    op.drop_column("procurement_purchase_orders", "request_key")
