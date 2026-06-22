"""Add Agent workflow event log table.

Revision ID: 0008_workflow_events
Revises: 0007_workflow_platform
Create Date: 2026-06-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_workflow_events"
down_revision: str | None = "0007_workflow_platform"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workflow_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("workflow_instance_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workflow_step_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("actor_role_key", sa.Text(), nullable=True),
        sa.Column("actor_user_id", sa.Text(), nullable=True),
        sa.Column("from_status", sa.Text(), nullable=True),
        sa.Column("to_status", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("correlation_id", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["workflow_instance_id"],
            ["workflow_instances.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workflow_step_id"],
            ["workflow_steps.id"],
            ondelete="SET NULL",
        ),
    )
    op.create_index(
        "ix_workflow_events_instance_created",
        "workflow_events",
        ["workflow_instance_id", "created_at"],
    )
    op.create_index(
        "ix_workflow_events_step_created",
        "workflow_events",
        ["workflow_step_id", "created_at"],
    )
    op.create_index(
        "ix_workflow_events_type_created",
        "workflow_events",
        ["event_type", "created_at"],
    )
    op.create_index(
        "ix_workflow_events_actor",
        "workflow_events",
        ["actor_role_key", "actor_user_id"],
    )
    op.create_index(
        "ix_workflow_events_correlation",
        "workflow_events",
        ["correlation_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_workflow_events_correlation", table_name="workflow_events")
    op.drop_index("ix_workflow_events_actor", table_name="workflow_events")
    op.drop_index("ix_workflow_events_type_created", table_name="workflow_events")
    op.drop_index("ix_workflow_events_step_created", table_name="workflow_events")
    op.drop_index("ix_workflow_events_instance_created", table_name="workflow_events")
    op.drop_table("workflow_events")
