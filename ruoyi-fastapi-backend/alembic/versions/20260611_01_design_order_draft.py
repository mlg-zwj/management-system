"""add design order draft table

Revision ID: 20260611_01
Revises: 20260610_01
Create Date: 2026-06-11 10:20:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260611_01'
down_revision: Union[str, Sequence[str], None] = '20260610_01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'design_order_draft',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('draft_no', sa.String(length=50), nullable=False),
        sa.Column('session_id', sa.BigInteger(), nullable=True),
        sa.Column('legacy_request_id', sa.BigInteger(), nullable=True),
        sa.Column('legacy_request_no', sa.String(length=50), nullable=True),
        sa.Column('mold_code', sa.String(length=100), nullable=True),
        sa.Column('sheet_type', sa.String(length=50), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=True),
        sa.Column('parsed_payload_json', sa.Text(), nullable=False),
        sa.Column('tech_requirements_json', sa.Text(), nullable=True),
        sa.Column('design_order_type', sa.String(length=50), nullable=True),
        sa.Column('design_order_sub_type', sa.String(length=50), nullable=True),
        sa.Column('urgency_level', sa.String(length=20), nullable=True),
        sa.Column('expected_date', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='pending'),
        sa.Column('approval_user_id', sa.BigInteger(), nullable=True),
        sa.Column('approval_user_name', sa.String(length=50), nullable=True),
        sa.Column('approval_time', sa.DateTime(), nullable=True),
        sa.Column('reject_reason', sa.Text(), nullable=True),
        sa.Column('converted_request_id', sa.BigInteger(), nullable=True),
        sa.Column('converted_request_no', sa.String(length=50), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_by', sa.BigInteger(), nullable=True),
        sa.Column('updated_by', sa.BigInteger(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('is_deleted', sa.SmallInteger(), nullable=True, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('draft_no'),
        if_not_exists=True,
    )
    op.create_index('idx_design_order_draft_status', 'design_order_draft', ['status', 'created_at'], unique=False, if_not_exists=True)
    op.create_index('idx_design_order_draft_mold', 'design_order_draft', ['mold_code'], unique=False, if_not_exists=True)
    op.create_index('idx_design_order_draft_session', 'design_order_draft', ['session_id'], unique=False, if_not_exists=True)
    op.create_index(
        'idx_design_order_draft_converted_request',
        'design_order_draft',
        ['converted_request_id'],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index('idx_design_order_draft_converted_request', table_name='design_order_draft', if_exists=True)
    op.drop_index('idx_design_order_draft_session', table_name='design_order_draft', if_exists=True)
    op.drop_index('idx_design_order_draft_mold', table_name='design_order_draft', if_exists=True)
    op.drop_index('idx_design_order_draft_status', table_name='design_order_draft', if_exists=True)
    op.drop_table('design_order_draft', if_exists=True)
