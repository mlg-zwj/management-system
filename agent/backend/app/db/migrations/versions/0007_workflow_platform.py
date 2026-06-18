"""Add Agent workflow platform tables.

Revision ID: 0007_workflow_platform
Revises: 0006_agent_task_platform
Create Date: 2026-06-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_workflow_platform"
down_revision: str | None = "0006_agent_task_platform"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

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


def upgrade() -> None:
    op.create_table(
        "workflow_instances",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("workflow_key", sa.Text(), nullable=False),
        sa.Column("workflow_version", sa.Text(), nullable=True),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("source_system", sa.Text(), nullable=False, server_default=sa.text("'agent'")),
        sa.Column("source_biz_type", sa.Text(), nullable=True),
        sa.Column("source_biz_id", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("current_step_key", sa.Text(), nullable=True),
        sa.Column("owner_role_key", sa.Text(), nullable=True),
        sa.Column("owner_user_id", sa.Text(), nullable=True),
        sa.Column("owner_partner_id", sa.Text(), nullable=True),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "result",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("correlation_id", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint(WORKFLOW_STATUS_SQL, name="ck_workflow_instances_status"),
    )
    op.create_index(
        "ix_workflow_instances_source",
        "workflow_instances",
        ["domain", "source_system", "source_biz_type", "source_biz_id"],
    )
    op.create_index(
        "ix_workflow_instances_status_owner",
        "workflow_instances",
        ["status", "owner_role_key", "updated_at"],
    )
    op.create_index(
        "ix_workflow_instances_correlation",
        "workflow_instances",
        ["correlation_id"],
    )

    op.create_table(
        "workflow_steps",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("workflow_instance_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("step_key", sa.Text(), nullable=False),
        sa.Column("step_type", sa.Text(), nullable=False),
        sa.Column("role_key", sa.Text(), nullable=True),
        sa.Column("assignee_user_id", sa.Text(), nullable=True),
        sa.Column("assignee_partner_id", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column(
            "input_payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "output_payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "error",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            ["workflow_instance_id"],
            ["workflow_instances.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(WORKFLOW_STATUS_SQL, name="ck_workflow_steps_status"),
    )
    op.create_index(
        "ix_workflow_steps_instance_step",
        "workflow_steps",
        ["workflow_instance_id", "step_key"],
    )
    op.create_index(
        "ix_workflow_steps_status_role",
        "workflow_steps",
        ["status", "role_key", "updated_at"],
    )
    op.create_index(
        "ix_workflow_steps_assignee",
        "workflow_steps",
        ["assignee_user_id", "assignee_partner_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_workflow_steps_assignee", table_name="workflow_steps")
    op.drop_index("ix_workflow_steps_status_role", table_name="workflow_steps")
    op.drop_index("ix_workflow_steps_instance_step", table_name="workflow_steps")
    op.drop_table("workflow_steps")

    op.drop_index("ix_workflow_instances_correlation", table_name="workflow_instances")
    op.drop_index("ix_workflow_instances_status_owner", table_name="workflow_instances")
    op.drop_index("ix_workflow_instances_source", table_name="workflow_instances")
    op.drop_table("workflow_instances")
