"""add purchase supplier ai dispatch tables

Revision ID: 20260605_01
Revises: None
Create Date: 2026-06-05 17:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '20260605_01'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'purchase_supplier_ai_dispatch',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False, comment='主键'),
        sa.Column('source_type', sa.String(length=50), nullable=False, comment='来源类型：purchase_order/split_group/purchase_request'),
        sa.Column('source_id', sa.BigInteger(), nullable=False, comment='ERP 来源单据 ID'),
        sa.Column('source_no', sa.String(length=100), nullable=True, comment='ERP 来源单据编号'),
        sa.Column('supplier_id', sa.BigInteger(), nullable=False, comment='供应商 partner.id'),
        sa.Column('supplier_code', sa.String(length=100), nullable=True, comment='供应商编码快照'),
        sa.Column('supplier_name', sa.String(length=200), nullable=True, comment='供应商名称快照'),
        sa.Column('stage', sa.String(length=30), nullable=False, server_default='quote', comment='阶段：quote/accept/followup'),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='quote_pending', comment='当前状态'),
        sa.Column('priority_index', sa.Integer(), nullable=True, server_default='0', comment='供应商派发优先级'),
        sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=True, server_default=sa.text("'{}'::jsonb"), comment='派发给供应商的订单内容快照'),
        sa.Column('reply', postgresql.JSONB(astext_type=sa.Text()), nullable=True, comment='供应商最新回复或报价内容'),
        sa.Column('published_at', sa.DateTime(), nullable=True, comment='派发时间'),
        sa.Column('replied_at', sa.DateTime(), nullable=True, comment='供应商回复时间'),
        sa.Column('deadline_at', sa.DateTime(), nullable=True, comment='响应截止时间'),
        sa.Column('expired_at', sa.DateTime(), nullable=True, comment='过期时间'),
        sa.Column('submitted_to_erp_at', sa.DateTime(), nullable=True, comment='提交回 ERP 时间'),
        sa.Column('closed_at', sa.DateTime(), nullable=True, comment='关闭时间'),
        sa.Column('closed_reason', sa.String(length=500), nullable=True, comment='关闭原因'),
        sa.Column('external_order_id', sa.String(length=100), nullable=True, comment='外部采购 AI 订单 ID'),
        sa.Column('external_session_id', sa.String(length=100), nullable=True, comment='外部采购 AI 会话 ID'),
        sa.Column('remark', sa.String(length=500), nullable=True, comment='备注'),
        sa.Column('created_by', sa.BigInteger(), nullable=True, comment='创建人'),
        sa.Column('updated_by', sa.BigInteger(), nullable=True, comment='更新人'),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP'), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP'), comment='更新时间'),
        sa.Column('is_deleted', sa.SmallInteger(), nullable=True, server_default='0', comment='软删除标记'),
        sa.PrimaryKeyConstraint('id'),
        comment='采购供应商 AI 派发任务表',
        if_not_exists=True,
    )
    op.create_index('idx_ps_ai_dispatch_source', 'purchase_supplier_ai_dispatch', ['source_type', 'source_id'], unique=False, if_not_exists=True)
    op.create_index('idx_ps_ai_dispatch_supplier_status', 'purchase_supplier_ai_dispatch', ['supplier_id', 'stage', 'status'], unique=False, if_not_exists=True)
    op.create_index('idx_ps_ai_dispatch_external_session', 'purchase_supplier_ai_dispatch', ['external_session_id'], unique=False, if_not_exists=True)
    op.create_index('idx_ps_ai_dispatch_deadline', 'purchase_supplier_ai_dispatch', ['deadline_at'], unique=False, if_not_exists=True)

    op.create_table(
        'purchase_supplier_ai_message',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False, comment='主键'),
        sa.Column('dispatch_id', sa.BigInteger(), nullable=False, comment='purchase_supplier_ai_dispatch.id'),
        sa.Column('external_session_id', sa.String(length=100), nullable=True, comment='外部采购 AI 会话 ID'),
        sa.Column('external_message_id', sa.String(length=100), nullable=True, comment='外部消息 ID'),
        sa.Column('event_type', sa.String(length=50), nullable=True, comment='事件类型：message/status_change/callback/snapshot'),
        sa.Column('role', sa.String(length=30), nullable=False, comment='角色：supplier/procurement/ai/system'),
        sa.Column('content', sa.Text(), nullable=True, comment='消息内容'),
        sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=True, comment='消息或事件原始载荷'),
        sa.Column('sender_user_id', sa.BigInteger(), nullable=True, comment='发送人用户 ID'),
        sa.Column('sender_name', sa.String(length=100), nullable=True, comment='发送人名称'),
        sa.Column('sequence_no', sa.Integer(), nullable=True, server_default='0', comment='消息顺序号'),
        sa.Column('occurred_at', sa.DateTime(), nullable=True, comment='业务发生时间'),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP'), comment='创建时间'),
        sa.PrimaryKeyConstraint('id'),
        comment='采购供应商 AI 派发消息表',
        if_not_exists=True,
    )
    op.create_index('idx_ps_ai_message_dispatch_time', 'purchase_supplier_ai_message', ['dispatch_id', 'created_at'], unique=False, if_not_exists=True)
    op.create_index('idx_ps_ai_message_external_session', 'purchase_supplier_ai_message', ['external_session_id'], unique=False, if_not_exists=True)
    op.create_index('idx_ps_ai_message_external_message', 'purchase_supplier_ai_message', ['external_message_id'], unique=False, if_not_exists=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('idx_ps_ai_message_external_message', table_name='purchase_supplier_ai_message', if_exists=True)
    op.drop_index('idx_ps_ai_message_external_session', table_name='purchase_supplier_ai_message', if_exists=True)
    op.drop_index('idx_ps_ai_message_dispatch_time', table_name='purchase_supplier_ai_message', if_exists=True)
    op.drop_table('purchase_supplier_ai_message', if_exists=True)

    op.drop_index('idx_ps_ai_dispatch_deadline', table_name='purchase_supplier_ai_dispatch', if_exists=True)
    op.drop_index('idx_ps_ai_dispatch_external_session', table_name='purchase_supplier_ai_dispatch', if_exists=True)
    op.drop_index('idx_ps_ai_dispatch_supplier_status', table_name='purchase_supplier_ai_dispatch', if_exists=True)
    op.drop_index('idx_ps_ai_dispatch_source', table_name='purchase_supplier_ai_dispatch', if_exists=True)
    op.drop_table('purchase_supplier_ai_dispatch', if_exists=True)
