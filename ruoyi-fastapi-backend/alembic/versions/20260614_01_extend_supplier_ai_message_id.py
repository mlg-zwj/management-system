"""extend purchase supplier ai message external id

Revision ID: 20260614_01
Revises: 20260605_01
Create Date: 2026-06-14 15:20:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20260614_01'
down_revision: Union[str, Sequence[str], None] = '20260605_01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'purchase_supplier_ai_message',
        'external_message_id',
        existing_type=sa.String(length=100),
        type_=sa.String(length=500),
        existing_nullable=True,
        existing_comment='外部消息 ID',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'purchase_supplier_ai_message',
        'external_message_id',
        existing_type=sa.String(length=500),
        type_=sa.String(length=100),
        existing_nullable=True,
        existing_comment='外部消息 ID',
    )
