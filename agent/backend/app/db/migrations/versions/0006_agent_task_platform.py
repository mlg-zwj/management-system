"""Add unified Agent task platform.

Revision ID: 0006_agent_task_platform
Revises: 0005_proc_callbacks
Create Date: 2026-06-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_agent_task_platform"
down_revision: str | None = "0005_proc_callbacks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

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

def upgrade() -> None:
    op.create_table(
        "agent_tasks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("task_type", sa.Text(), nullable=False),
        sa.Column("source_system", sa.Text(), nullable=False, server_default=sa.text("'agent'")),
        sa.Column("source_biz_type", sa.Text(), nullable=True),
        sa.Column("source_biz_id", sa.Text(), nullable=True),
        sa.Column("role_key", sa.Text(), nullable=False),
        sa.Column("assignee_user_id", sa.Text(), nullable=True),
        sa.Column("assignee_partner_id", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("priority", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("correlation_id", sa.Text(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint(TASK_STATUS_SQL, name="ck_agent_tasks_status"),
    )
    op.create_index(
        "ix_agent_tasks_role_status",
        "agent_tasks",
        ["role_key", "status", "updated_at"],
    )
    op.create_index(
        "ix_agent_tasks_assignee_user",
        "agent_tasks",
        ["assignee_user_id", "status"],
    )
    op.create_index(
        "ix_agent_tasks_assignee_partner",
        "agent_tasks",
        ["assignee_partner_id", "status"],
    )
    op.create_index(
        "ix_agent_tasks_source",
        "agent_tasks",
        ["source_system", "source_biz_type", "source_biz_id"],
    )
    op.create_index(
        "ux_agent_tasks_source_identity",
        "agent_tasks",
        ["domain", "task_type", "role_key", "source_system", "source_biz_type", "source_biz_id"],
        unique=True,
        postgresql_where=sa.text("source_biz_type IS NOT NULL AND source_biz_id IS NOT NULL"),
    )
    op.create_index(
        "ix_agent_tasks_domain_type",
        "agent_tasks",
        ["domain", "task_type", "status"],
    )
    op.create_index("ix_agent_tasks_correlation", "agent_tasks", ["correlation_id"])

    op.create_table(
        "agent_task_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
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
        sa.ForeignKeyConstraint(["task_id"], ["agent_tasks.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_agent_task_events_task_created",
        "agent_task_events",
        ["task_id", "created_at"],
    )
    op.create_index(
        "ix_agent_task_events_type_created",
        "agent_task_events",
        ["event_type", "created_at"],
    )
    op.create_index(
        "ix_agent_task_events_actor",
        "agent_task_events",
        ["actor_role_key", "actor_user_id"],
    )
    op.create_index(
        "ix_agent_task_events_correlation",
        "agent_task_events",
        ["correlation_id"],
    )

def downgrade() -> None:
    op.drop_index("ix_agent_task_events_correlation", table_name="agent_task_events")
    op.drop_index("ix_agent_task_events_actor", table_name="agent_task_events")
    op.drop_index("ix_agent_task_events_type_created", table_name="agent_task_events")
    op.drop_index("ix_agent_task_events_task_created", table_name="agent_task_events")
    op.drop_table("agent_task_events")

    op.drop_index("ix_agent_tasks_correlation", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_domain_type", table_name="agent_tasks")
    op.drop_index("ux_agent_tasks_source_identity", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_source", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_assignee_partner", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_assignee_user", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_role_status", table_name="agent_tasks")
    op.drop_table("agent_tasks")
