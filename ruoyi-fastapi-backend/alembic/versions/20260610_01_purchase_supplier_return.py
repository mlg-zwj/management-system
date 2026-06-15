"""add purchase supplier return tables

Revision ID: 20260610_01
Revises: 20260605_01
Create Date: 2026-06-10 16:20:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260610_01'
down_revision: Union[str, Sequence[str], None] = '20260605_01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'purchase_supplier_return',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('return_no', sa.String(length=50), nullable=False),
        sa.Column('inbound_id', sa.BigInteger(), nullable=False),
        sa.Column('inbound_no', sa.String(length=50), nullable=True),
        sa.Column('order_id', sa.BigInteger(), nullable=True),
        sa.Column('order_no', sa.String(length=50), nullable=True),
        sa.Column('supplier_id', sa.BigInteger(), nullable=True),
        sa.Column('supplier_name', sa.String(length=200), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='confirmed'),
        sa.Column('returned_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.BigInteger(), nullable=True),
        sa.Column('updated_by', sa.BigInteger(), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('is_deleted', sa.SmallInteger(), nullable=True, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('return_no'),
        if_not_exists=True,
    )
    op.create_index('idx_ps_return_inbound', 'purchase_supplier_return', ['inbound_id', 'status'], unique=False, if_not_exists=True)

    op.create_table(
        'purchase_supplier_return_detail',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('return_id', sa.BigInteger(), nullable=False),
        sa.Column('inbound_id', sa.BigInteger(), nullable=False),
        sa.Column('inbound_detail_id', sa.BigInteger(), nullable=False),
        sa.Column('material_batch_id', sa.BigInteger(), nullable=True),
        sa.Column('batch_no', sa.String(length=50), nullable=True),
        sa.Column('supplier_delivery_id', sa.BigInteger(), nullable=True),
        sa.Column('supplier_delivery_detail_id', sa.BigInteger(), nullable=True),
        sa.Column('order_id', sa.BigInteger(), nullable=True),
        sa.Column('order_no', sa.String(length=50), nullable=True),
        sa.Column('order_detail_id', sa.BigInteger(), nullable=True),
        sa.Column('material_id', sa.BigInteger(), nullable=True),
        sa.Column('material_no', sa.String(length=50), nullable=True),
        sa.Column('material_name', sa.String(length=200), nullable=True),
        sa.Column('specification', sa.String(length=200), nullable=True),
        sa.Column('unit', sa.String(length=20), nullable=True),
        sa.Column('inbound_qty', sa.Numeric(12, 3), nullable=False, server_default='0'),
        sa.Column('return_qty', sa.Numeric(12, 3), nullable=False, server_default='0'),
        sa.Column('reissued_qty', sa.Numeric(12, 3), nullable=False, server_default='0'),
        sa.Column('unit_price', sa.Numeric(10, 2), nullable=True),
        sa.Column('mold_id', sa.BigInteger(), nullable=True),
        sa.Column('mold_no', sa.String(length=50), nullable=True),
        sa.Column('part_id', sa.BigInteger(), nullable=True),
        sa.Column('part_name', sa.String(length=100), nullable=True),
        sa.Column('warehouse', sa.String(length=100), nullable=True),
        sa.Column('reason', sa.String(length=500), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        if_not_exists=True,
    )
    op.create_index(
        'idx_ps_return_detail_inbound_detail',
        'purchase_supplier_return_detail',
        ['inbound_detail_id'],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        'idx_ps_return_detail_delivery_detail',
        'purchase_supplier_return_detail',
        ['supplier_delivery_detail_id'],
        unique=False,
        if_not_exists=True,
    )

def downgrade() -> None:
    op.drop_index('idx_ps_return_detail_delivery_detail', table_name='purchase_supplier_return_detail', if_exists=True)
    op.drop_index('idx_ps_return_detail_inbound_detail', table_name='purchase_supplier_return_detail', if_exists=True)
    op.drop_table('purchase_supplier_return_detail', if_exists=True)
    op.drop_index('idx_ps_return_inbound', table_name='purchase_supplier_return', if_exists=True)
    op.drop_table('purchase_supplier_return', if_exists=True)
