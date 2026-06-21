"""workflow phase1 instance nodes and cc tasks

Revision ID: 20260621_01
Revises: 20260611_01, 20260614_01
Create Date: 2026-06-21 11:05:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260621_01'
down_revision: Union[str, Sequence[str], None] = ('20260611_01', '20260614_01')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('wf_node_definition', sa.Column('selection_mode', sa.String(length=32), nullable=True, server_default='role_auto'), if_not_exists=True)
    op.add_column('wf_node_definition', sa.Column('allow_submitter_override', sa.SmallInteger(), nullable=True, server_default='0'), if_not_exists=True)
    op.add_column('wf_node_definition', sa.Column('comment_required', sa.SmallInteger(), nullable=True, server_default='0'), if_not_exists=True)
    op.add_column('wf_node_definition', sa.Column('node_config_json', sa.Text(), nullable=True), if_not_exists=True)

    op.add_column('wf_process_instance', sa.Column('template_code', sa.String(length=50), nullable=True), if_not_exists=True)
    op.add_column('wf_process_instance', sa.Column('template_version', sa.Integer(), nullable=True), if_not_exists=True)
    op.add_column('wf_process_instance', sa.Column('approval_plan_json', sa.Text(), nullable=True), if_not_exists=True)
    op.add_column('wf_process_instance', sa.Column('cc_plan_json', sa.Text(), nullable=True), if_not_exists=True)

    op.create_table(
        'wf_instance_node',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('instance_id', sa.BigInteger(), nullable=False),
        sa.Column('process_code', sa.String(length=50), nullable=False),
        sa.Column('node_id', sa.BigInteger(), nullable=True),
        sa.Column('node_code', sa.String(length=50), nullable=False),
        sa.Column('node_name', sa.String(length=100), nullable=False),
        sa.Column('node_order', sa.Integer(), nullable=False),
        sa.Column('node_type', sa.String(length=20), nullable=False),
        sa.Column('selection_mode', sa.String(length=32), nullable=True),
        sa.Column('approver_type', sa.String(length=20), nullable=True),
        sa.Column('approver_role_ids', sa.Text(), nullable=True),
        sa.Column('approver_user_ids', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=32), nullable=True, server_default='waiting'),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('action_user_id', sa.BigInteger(), nullable=True),
        sa.Column('action_user_name', sa.String(length=100), nullable=True),
        sa.Column('action_comment', sa.Text(), nullable=True),
        sa.Column('extra_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('is_deleted', sa.SmallInteger(), nullable=True, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
        if_not_exists=True,
    )
    op.create_index('idx_wf_instance_node_instance_order', 'wf_instance_node', ['instance_id', 'node_order'], unique=False, if_not_exists=True)
    op.create_index('idx_wf_instance_node_status', 'wf_instance_node', ['status'], unique=False, if_not_exists=True)
    op.create_index('idx_wf_instance_node_process', 'wf_instance_node', ['process_code'], unique=False, if_not_exists=True)

    op.create_table(
        'wf_cc_task',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('instance_id', sa.BigInteger(), nullable=False),
        sa.Column('business_type', sa.String(length=50), nullable=False),
        sa.Column('business_id', sa.BigInteger(), nullable=False),
        sa.Column('business_no', sa.String(length=100), nullable=True),
        sa.Column('cc_user_id', sa.BigInteger(), nullable=False),
        sa.Column('cc_user_name', sa.String(length=100), nullable=True),
        sa.Column('message_id', sa.BigInteger(), nullable=True),
        sa.Column('status', sa.String(length=32), nullable=True, server_default='unread'),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.Column('is_deleted', sa.SmallInteger(), nullable=True, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
        if_not_exists=True,
    )
    op.create_index('idx_wf_cc_task_user_status', 'wf_cc_task', ['cc_user_id', 'status'], unique=False, if_not_exists=True)
    op.create_index('idx_wf_cc_task_instance', 'wf_cc_task', ['instance_id'], unique=False, if_not_exists=True)
    op.create_index('idx_wf_cc_task_business', 'wf_cc_task', ['business_type', 'business_id'], unique=False, if_not_exists=True)


def downgrade() -> None:
    op.drop_index('idx_wf_cc_task_business', table_name='wf_cc_task', if_exists=True)
    op.drop_index('idx_wf_cc_task_instance', table_name='wf_cc_task', if_exists=True)
    op.drop_index('idx_wf_cc_task_user_status', table_name='wf_cc_task', if_exists=True)
    op.drop_table('wf_cc_task', if_exists=True)

    op.drop_index('idx_wf_instance_node_process', table_name='wf_instance_node', if_exists=True)
    op.drop_index('idx_wf_instance_node_status', table_name='wf_instance_node', if_exists=True)
    op.drop_index('idx_wf_instance_node_instance_order', table_name='wf_instance_node', if_exists=True)
    op.drop_table('wf_instance_node', if_exists=True)

    op.drop_column('wf_process_instance', 'cc_plan_json', if_exists=True)
    op.drop_column('wf_process_instance', 'approval_plan_json', if_exists=True)
    op.drop_column('wf_process_instance', 'template_version', if_exists=True)
    op.drop_column('wf_process_instance', 'template_code', if_exists=True)

    op.drop_column('wf_node_definition', 'node_config_json', if_exists=True)
    op.drop_column('wf_node_definition', 'comment_required', if_exists=True)
    op.drop_column('wf_node_definition', 'allow_submitter_override', if_exists=True)
    op.drop_column('wf_node_definition', 'selection_mode', if_exists=True)
