from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Text, Integer, SmallInteger, DateTime
from config.database import Base


class ProcessDefinition(Base):
    __tablename__ = 'wf_process_definition'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    process_code = Column(String(50), unique=True, nullable=False)
    process_name = Column(String(100), nullable=False)
    process_type = Column(String(50), nullable=False)
    description = Column(Text)
    status = Column(String(20), default='active')
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, default=0)
    created_by = Column(BigInteger)
    updated_by = Column(BigInteger)


class NodeDefinition(Base):
    __tablename__ = 'wf_node_definition'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    process_id = Column(BigInteger, nullable=False)
    node_code = Column(String(50), nullable=False)
    node_name = Column(String(100), nullable=False)
    node_type = Column(String(20), nullable=False)
    node_order = Column(Integer, nullable=False)
    approver_type = Column(String(20), nullable=False)
    approver_ids = Column(Text)
    role_ids = Column(Text)
    selection_mode = Column(String(32), default='role_auto')
    allow_submitter_override = Column(SmallInteger, default=0)
    comment_required = Column(SmallInteger, default=0)
    node_config_json = Column(Text)
    next_node_id = Column(BigInteger)
    reject_node_id = Column(BigInteger)
    timeout_hours = Column(Integer)
    timeout_action = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, default=0)


class ProcessInstance(Base):
    __tablename__ = 'wf_process_instance'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    process_id = Column(BigInteger, nullable=False)
    process_code = Column(String(50), nullable=False)
    process_name = Column(String(100), nullable=False)
    template_code = Column(String(50))
    template_version = Column(Integer)
    business_type = Column(String(50), nullable=False)
    business_id = Column(BigInteger, nullable=False)
    business_no = Column(String(100))
    title = Column(String(200))
    initiator_id = Column(BigInteger, nullable=False)
    initiator_name = Column(String(100), nullable=False)
    current_node_id = Column(BigInteger)
    current_node_name = Column(String(100))
    status = Column(String(20), default='pending')
    approval_plan_json = Column(Text)
    cc_plan_json = Column(Text)
    start_time = Column(DateTime, default=datetime.now)
    end_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, default=0)


class ApprovalRecord(Base):
    __tablename__ = 'wf_approval_record'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    instance_id = Column(BigInteger, nullable=False)
    node_id = Column(BigInteger, nullable=False)
    node_name = Column(String(100), nullable=False)
    approver_id = Column(BigInteger, nullable=False)
    approver_name = Column(String(100), nullable=False)
    action = Column(String(20), nullable=False)
    comment = Column(Text)
    attachment = Column(String(500))
    action_time = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)


class TodoTask(Base):
    __tablename__ = 'wf_todo_task'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    instance_id = Column(BigInteger, nullable=False)
    node_id = Column(BigInteger, nullable=False)
    node_name = Column(String(100), nullable=False)
    business_type = Column(String(50), nullable=False)
    business_id = Column(BigInteger, nullable=False)
    business_no = Column(String(100))
    title = Column(String(200))
    assignee_id = Column(BigInteger, nullable=False)
    assignee_name = Column(String(100), nullable=False)
    status = Column(String(20), default='pending')
    due_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, default=0)


class InstanceNode(Base):
    __tablename__ = 'wf_instance_node'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    instance_id = Column(BigInteger, nullable=False)
    process_code = Column(String(50), nullable=False)
    node_id = Column(BigInteger)
    node_code = Column(String(50), nullable=False)
    node_name = Column(String(100), nullable=False)
    node_order = Column(Integer, nullable=False)
    node_type = Column(String(20), nullable=False)
    selection_mode = Column(String(32))
    approver_type = Column(String(20))
    approver_role_ids = Column(Text)
    approver_user_ids = Column(Text)
    status = Column(String(32), default='waiting')
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    action_user_id = Column(BigInteger)
    action_user_name = Column(String(100))
    action_comment = Column(Text)
    extra_json = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, default=0)


class CcTask(Base):
    __tablename__ = 'wf_cc_task'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    instance_id = Column(BigInteger, nullable=False)
    business_type = Column(String(50), nullable=False)
    business_id = Column(BigInteger, nullable=False)
    business_no = Column(String(100))
    cc_user_id = Column(BigInteger, nullable=False)
    cc_user_name = Column(String(100))
    message_id = Column(BigInteger)
    status = Column(String(32), default='unread')
    created_at = Column(DateTime, default=datetime.now)
    read_at = Column(DateTime)
    is_deleted = Column(SmallInteger, default=0)
