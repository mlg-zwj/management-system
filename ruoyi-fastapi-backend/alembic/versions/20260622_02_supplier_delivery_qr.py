"""supplier delivery qr fields

Revision ID: 20260622_02
Revises: 20260622_01
Create Date: 2026-06-22 11:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260622_02'
down_revision: Union[str, Sequence[str], None] = '20260622_01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'purchase_supplier_delivery',
        sa.Column('qr_token', sa.String(length=100), nullable=True, comment='delivery qr token'),
        if_not_exists=True,
    )
    op.add_column(
        'purchase_supplier_delivery',
        sa.Column('qr_version', sa.SmallInteger(), nullable=True, server_default='1', comment='delivery qr version'),
        if_not_exists=True,
    )
    op.add_column(
        'purchase_supplier_delivery',
        sa.Column('qr_code_url', sa.String(length=500), nullable=True, comment='delivery qr scan url'),
        if_not_exists=True,
    )
    op.add_column(
        'purchase_supplier_delivery',
        sa.Column('qr_generated_at', sa.DateTime(), nullable=True, comment='delivery qr generated at'),
        if_not_exists=True,
    )
    op.create_index(
        'idx_purchase_supplier_delivery_qr_token',
        'purchase_supplier_delivery',
        ['qr_token'],
        unique=True,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index('idx_purchase_supplier_delivery_qr_token', table_name='purchase_supplier_delivery', if_exists=True)
    op.drop_column('purchase_supplier_delivery', 'qr_generated_at', if_exists=True)
    op.drop_column('purchase_supplier_delivery', 'qr_code_url', if_exists=True)
    op.drop_column('purchase_supplier_delivery', 'qr_version', if_exists=True)
    op.drop_column('purchase_supplier_delivery', 'qr_token', if_exists=True)
