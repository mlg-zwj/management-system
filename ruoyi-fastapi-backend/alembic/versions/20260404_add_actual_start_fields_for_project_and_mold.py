"""add actual start fields for project and mold

Revision ID: 20260404_actual_start
Revises:
Create Date: 2026-04-04 16:45:00
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20260404_actual_start'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('project', sa.Column('actual_start_date', sa.DateTime(), nullable=True, comment='实际开始日期'))
    op.add_column('mold', sa.Column('actual_start_time', sa.DateTime(), nullable=True, comment='实际开始时间'))

    op.execute(
        """
        UPDATE project
        SET actual_start_date = production_end_date
        WHERE actual_start_date IS NULL
          AND production_end_date IS NOT NULL
        """
    )
    op.execute(
        """
        UPDATE mold
        SET actual_start_time = production_end_time
        WHERE actual_start_time IS NULL
          AND production_end_time IS NOT NULL
        """
    )


def downgrade() -> None:
    op.drop_column('mold', 'actual_start_time')
    op.drop_column('project', 'actual_start_date')
