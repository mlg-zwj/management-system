"""sync repair order flow sequences

Revision ID: 20260406_repair_order_flow_seq
Revises: 20260404_actual_start
Create Date: 2026-04-06 14:40:00
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = '20260406_repair_order_flow_seq'
down_revision = '20260404_actual_start'
branch_labels = None
depends_on = None


def _sync_identity_sequence(table_name: str) -> None:
    op.execute(
        f"""
        SELECT setval(
            pg_get_serial_sequence('public.{table_name}', 'id'),
            COALESCE((SELECT MAX(id) FROM public.{table_name}), 0) + 1,
            false
        )
        """
    )


def upgrade() -> None:
    for table_name in (
        'repair_order_plan',
        'repair_order_review',
        'repair_order_progress',
        'repair_order_acceptance',
        'repair_order_action_log',
    ):
        _sync_identity_sequence(table_name)


def downgrade() -> None:
    pass
