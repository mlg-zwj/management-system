"""Add procurement trace events projection.

Revision ID: 0009_proc_trace_events
Revises: 0008_workflow_events
Create Date: 2026-06-20
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_proc_trace_events"
down_revision: str | None = "0008_workflow_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "procurement_trace_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("trace_key", sa.Text(), nullable=False),
        sa.Column("dedupe_key", sa.Text(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False, server_default=sa.text("'agent'")),
        sa.Column("correlation_id", sa.Text(), nullable=True),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("status_label", sa.Text(), nullable=False),
        sa.Column("responsible_role", sa.Text(), nullable=True),
        sa.Column("blocker", sa.Text(), nullable=True),
        sa.Column("next_action", sa.Text(), nullable=True),
        sa.Column("actor_role_key", sa.Text(), nullable=True),
        sa.Column("actor_user_id", sa.Text(), nullable=True),
        sa.Column("request_no", sa.Text(), nullable=True),
        sa.Column("order_no", sa.Text(), nullable=True),
        sa.Column("part_no", sa.Text(), nullable=True),
        sa.Column("mold_no", sa.Text(), nullable=True),
        sa.Column("design_order_id", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "visible_roles",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "unread_roles",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ux_procurement_trace_events_dedupe",
        "procurement_trace_events",
        ["dedupe_key"],
        unique=True,
    )
    op.create_index(
        "ix_procurement_trace_events_trace_time",
        "procurement_trace_events",
        ["trace_key", "occurred_at"],
    )
    op.create_index(
        "ix_procurement_trace_events_request_no",
        "procurement_trace_events",
        ["request_no"],
    )
    op.create_index(
        "ix_procurement_trace_events_order_no",
        "procurement_trace_events",
        ["order_no"],
    )
    op.create_index(
        "ix_procurement_trace_events_part_no",
        "procurement_trace_events",
        ["part_no"],
    )
    op.create_index(
        "ix_procurement_trace_events_mold_no",
        "procurement_trace_events",
        ["mold_no"],
    )
    op.create_index(
        "ix_procurement_trace_events_design_order",
        "procurement_trace_events",
        ["design_order_id"],
    )
    op.create_index(
        "ix_procurement_trace_events_visible_roles",
        "procurement_trace_events",
        ["visible_roles"],
        postgresql_using="gin",
    )
    op.create_index(
        "ix_procurement_trace_events_unread_roles",
        "procurement_trace_events",
        ["unread_roles"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_procurement_trace_events_unread_roles", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_visible_roles", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_design_order", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_mold_no", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_part_no", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_order_no", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_request_no", table_name="procurement_trace_events")
    op.drop_index("ix_procurement_trace_events_trace_time", table_name="procurement_trace_events")
    op.drop_index("ux_procurement_trace_events_dedupe", table_name="procurement_trace_events")
    op.drop_table("procurement_trace_events")
