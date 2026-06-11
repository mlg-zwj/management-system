"""Add procurement supplier master data and local order publishing.

Revision ID: 0004_procurement_supplier_orders
Revises: 0003_supplier_inquiries
Create Date: 2026-06-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_procurement_supplier_orders"
down_revision: str | None = "0003_supplier_inquiries"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "procurement_suppliers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("external_supplier_id", sa.Integer(), nullable=True),
        sa.Column("supplier_code", sa.Text(), nullable=False),
        sa.Column("supplier_name", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("region", sa.Text(), nullable=True),
        sa.Column("contact_name", sa.Text(), nullable=True),
        sa.Column("contact_phone", sa.Text(), nullable=True),
        sa.Column("supplier_rank", sa.Integer(), nullable=True),
        sa.Column("payment_terms", sa.Text(), nullable=True),
        sa.Column("auth_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'active'")),
        sa.Column("remark", sa.Text(), nullable=True),
        sa.Column(
            "metadata",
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
        sa.UniqueConstraint("supplier_code", name="uq_procurement_suppliers_code"),
    )
    op.create_index(
        "ix_procurement_suppliers_auth_user",
        "procurement_suppliers",
        ["auth_user_id"],
    )
    op.create_index(
        "ix_procurement_suppliers_active_rank",
        "procurement_suppliers",
        ["is_active", "supplier_rank"],
    )
    op.create_index(
        "ix_procurement_suppliers_category_rank",
        "procurement_suppliers",
        ["category", "supplier_rank"],
    )

    op.create_table(
        "procurement_purchase_orders",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("source_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("buyer_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_no", sa.Text(), nullable=False),
        sa.Column("request_no", sa.Text(), nullable=True),
        sa.Column("order_type", sa.Text(), nullable=True),
        sa.Column("price_status", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'published'")),
        sa.Column("source_file_id", sa.Text(), nullable=True),
        sa.Column("source_filename", sa.Text(), nullable=True),
        sa.Column("source_file_path", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.ForeignKeyConstraint(["source_session_id"], ["agent_sessions.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_procurement_purchase_orders_buyer_created",
        "procurement_purchase_orders",
        ["buyer_user_id", "created_at"],
    )
    op.create_index(
        "ix_procurement_purchase_orders_status_created",
        "procurement_purchase_orders",
        ["status", "created_at"],
    )
    op.create_index(
        "ix_procurement_purchase_orders_order_no",
        "procurement_purchase_orders",
        ["order_no"],
    )

    op.create_table(
        "procurement_order_suppliers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("purchase_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("supplier_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("supplier_auth_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("supplier_code", sa.Text(), nullable=False),
        sa.Column("supplier_name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'published'")),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("reply", postgresql.JSONB(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replied_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.ForeignKeyConstraint(["supplier_id"], ["procurement_suppliers.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_procurement_order_suppliers_order",
        "procurement_order_suppliers",
        ["purchase_order_id"],
    )
    op.create_index(
        "ix_procurement_order_suppliers_auth_status",
        "procurement_order_suppliers",
        ["supplier_auth_user_id", "status"],
    )
    op.create_index(
        "ix_procurement_order_suppliers_supplier_status",
        "procurement_order_suppliers",
        ["supplier_code", "status"],
    )

    op.create_table(
        "procurement_order_exceptions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("order_supplier_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("supplier_auth_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("exception_type", sa.Text(), nullable=False, server_default=sa.text("'delay'")),
        sa.Column("part_name", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_delivery_date", sa.Text(), nullable=True),
        sa.Column("extra_days", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'submitted'")),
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
            ["order_supplier_id"],
            ["procurement_order_suppliers.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_procurement_order_exceptions_assignment",
        "procurement_order_exceptions",
        ["order_supplier_id", "created_at"],
    )
    op.create_index(
        "ix_procurement_order_exceptions_supplier",
        "procurement_order_exceptions",
        ["supplier_auth_user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_procurement_order_exceptions_supplier",
        table_name="procurement_order_exceptions",
    )
    op.drop_index(
        "ix_procurement_order_exceptions_assignment",
        table_name="procurement_order_exceptions",
    )
    op.drop_table("procurement_order_exceptions")

    op.drop_index(
        "ix_procurement_order_suppliers_supplier_status",
        table_name="procurement_order_suppliers",
    )
    op.drop_index(
        "ix_procurement_order_suppliers_auth_status",
        table_name="procurement_order_suppliers",
    )
    op.drop_index(
        "ix_procurement_order_suppliers_order",
        table_name="procurement_order_suppliers",
    )
    op.drop_table("procurement_order_suppliers")

    op.drop_index(
        "ix_procurement_purchase_orders_order_no",
        table_name="procurement_purchase_orders",
    )
    op.drop_index(
        "ix_procurement_purchase_orders_status_created",
        table_name="procurement_purchase_orders",
    )
    op.drop_index(
        "ix_procurement_purchase_orders_buyer_created",
        table_name="procurement_purchase_orders",
    )
    op.drop_table("procurement_purchase_orders")

    op.drop_index(
        "ix_procurement_suppliers_category_rank",
        table_name="procurement_suppliers",
    )
    op.drop_index(
        "ix_procurement_suppliers_active_rank",
        table_name="procurement_suppliers",
    )
    op.drop_index("ix_procurement_suppliers_auth_user", table_name="procurement_suppliers")
    op.drop_table("procurement_suppliers")
