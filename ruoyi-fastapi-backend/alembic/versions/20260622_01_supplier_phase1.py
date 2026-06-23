"""supplier phase1 quote and acceptance fields

Revision ID: 20260622_01
Revises: 20260621_01
Create Date: 2026-06-22 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260622_01'
down_revision: Union[str, Sequence[str], None] = '20260621_01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'purchase_order',
        sa.Column('supplier_promised_delivery_date', sa.DateTime(), nullable=True, comment='供应商承诺交期'),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_column('purchase_order', 'supplier_promised_delivery_date', if_exists=True)
