"""Add procurement supplier inquiries.

Revision ID: 0003_supplier_inquiries
Revises: 0002_session_events
Create Date: 2026-05-31
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_supplier_inquiries"
down_revision: str | None = "0002_session_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "procurement_supplier_inquiries",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=True),
        sa.Column("request_no", sa.Text(), nullable=True),
        sa.Column("group_id", sa.Integer(), nullable=False),
        sa.Column("group_name", sa.Text(), nullable=True),
        sa.Column("supplier_id", sa.Integer(), nullable=True),
        sa.Column("supplier_name", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("trace_id", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("reply", postgresql.JSONB(), nullable=True),
        sa.Column(
            "resume_state",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.ForeignKeyConstraint(["session_id"], ["agent_sessions.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_procurement_supplier_inquiries_session",
        "procurement_supplier_inquiries",
        ["session_id", "created_at"],
    )
    op.create_index(
        "ix_procurement_supplier_inquiries_status",
        "procurement_supplier_inquiries",
        ["status", "created_at"],
    )
    op.create_index(
        "ix_procurement_supplier_inquiries_group_supplier",
        "procurement_supplier_inquiries",
        ["group_id", "supplier_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_procurement_supplier_inquiries_group_supplier",
        table_name="procurement_supplier_inquiries",
    )
    op.drop_index(
        "ix_procurement_supplier_inquiries_status",
        table_name="procurement_supplier_inquiries",
    )
    op.drop_index(
        "ix_procurement_supplier_inquiries_session",
        table_name="procurement_supplier_inquiries",
    )
    op.drop_table("procurement_supplier_inquiries")
