"""Drop Agent-side procurement order projection tables.

Revision ID: 0010_drop_procurement_order_projections
Revises: 0009_proc_trace_events
Create Date: 2026-06-29
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0010_drop_procurement_order_projections"
down_revision: str | None = "0009_proc_trace_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DELETE FROM agent_task_events
        WHERE task_id IN (
            SELECT id
            FROM agent_tasks
            WHERE domain = 'procurement'
              AND (
                task_type IN ('procurement_intake', 'supplier_order_response')
                OR source_biz_type IN ('buyer_procurement_task', 'procurement_order_supplier')
              )
        )
        """
    )
    op.execute(
        """
        DELETE FROM agent_tasks
        WHERE domain = 'procurement'
          AND (
            task_type IN ('procurement_intake', 'supplier_order_response')
            OR source_biz_type IN ('buyer_procurement_task', 'procurement_order_supplier')
          )
        """
    )
    op.execute(
        """
        UPDATE agent_sessions
        SET state = state
          - 'buyer_procurement_tasks'
          - 'buyer_procurement_task_history'
          - 'supplier_orders'
        WHERE state ?| ARRAY[
          'buyer_procurement_tasks',
          'buyer_procurement_task_history',
          'supplier_orders'
        ]
        """
    )
    op.execute("DROP TABLE IF EXISTS procurement_followup_tasks CASCADE")
    op.execute("DROP TABLE IF EXISTS procurement_order_exceptions CASCADE")
    op.execute("DROP TABLE IF EXISTS procurement_order_suppliers CASCADE")
    op.execute("DROP TABLE IF EXISTS procurement_purchase_orders CASCADE")
    op.execute("DROP TABLE IF EXISTS procurement_suppliers CASCADE")


def downgrade() -> None:
    # The removed tables were historical projections. Recreate them by reverting to
    # migration 0004/0005 in a database backup if the old projection runtime is needed.
    pass
