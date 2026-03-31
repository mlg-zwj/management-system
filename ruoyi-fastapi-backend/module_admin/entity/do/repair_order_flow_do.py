from datetime import datetime

from sqlalchemy import BigInteger, DECIMAL, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class RepairOrderPlan(Base):
    __tablename__ = 'repair_order_plan'
    __table_args__ = {'comment': 'Repair order plan table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    repair_order_id = Column(BigInteger, nullable=False, index=True)
    plan_version = Column(Integer, nullable=False, default=1)
    plan_title = Column(String(200), nullable=False)
    plan_content = Column(Text, nullable=False)
    estimated_hours = Column(DECIMAL(10, 2), nullable=True)
    estimated_finish_time = Column(DateTime, nullable=True)
    need_reschedule = Column(SmallInteger, nullable=False, default=0)
    schedule_impact_level = Column(SmallInteger, nullable=False, default=1)
    review_status = Column(SmallInteger, nullable=False, default=1, comment='1-pending 2-approved 3-rejected')
    is_current = Column(SmallInteger, nullable=False, default=1)
    submit_by = Column(BigInteger, nullable=True)
    submit_by_name = Column(String(100), nullable=True)
    submit_time = Column(DateTime, nullable=True)
    review_time = Column(DateTime, nullable=True)
    review_comment = Column(String(1000), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)


class RepairOrderReview(Base):
    __tablename__ = 'repair_order_review'
    __table_args__ = {'comment': 'Repair order review table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    repair_order_id = Column(BigInteger, nullable=False, index=True)
    review_type = Column(SmallInteger, nullable=False, comment='1-approval 2-plan review 3-close review')
    review_node = Column(String(50), nullable=False)
    reviewer_id = Column(BigInteger, nullable=True)
    reviewer_name = Column(String(100), nullable=True)
    review_result = Column(SmallInteger, nullable=False, comment='1-pass 2-return 3-reject')
    review_comment = Column(String(1000), nullable=True)
    reviewed_at = Column(DateTime, nullable=False, default=datetime.now)


class RepairOrderProgress(Base):
    __tablename__ = 'repair_order_progress'
    __table_args__ = {'comment': 'Repair order progress table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    repair_order_id = Column(BigInteger, nullable=False, index=True)
    progress_stage = Column(String(50), nullable=True)
    progress_percent = Column(SmallInteger, nullable=True)
    action_desc = Column(Text, nullable=False)
    used_material = Column(String(500), nullable=True)
    used_tool = Column(String(500), nullable=True)
    reported_hours = Column(DECIMAL(10, 2), nullable=True)
    report_user_id = Column(BigInteger, nullable=True)
    report_user_name = Column(String(100), nullable=True)
    report_time = Column(DateTime, nullable=False, default=datetime.now)
    attachments = Column(Text, nullable=True, comment='附件列表，多个用逗号分隔')


class RepairOrderAcceptance(Base):
    __tablename__ = 'repair_order_acceptance'
    __table_args__ = {'comment': 'Repair order acceptance table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    repair_order_id = Column(BigInteger, nullable=False, index=True)
    acceptance_type = Column(SmallInteger, nullable=False, default=1)
    acceptance_result = Column(SmallInteger, nullable=False, comment='1-pass 2-return')
    acceptance_comment = Column(String(1000), nullable=True)
    accepter_id = Column(BigInteger, nullable=True)
    accepter_name = Column(String(100), nullable=True)
    accepted_at = Column(DateTime, nullable=False, default=datetime.now)


class RepairOrderActionLog(Base):
    __tablename__ = 'repair_order_action_log'
    __table_args__ = {'comment': 'Repair order action log table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    repair_order_id = Column(BigInteger, nullable=False, index=True)
    action_code = Column(String(50), nullable=False)
    action_name = Column(String(100), nullable=False)
    from_status = Column(SmallInteger, nullable=True)
    to_status = Column(SmallInteger, nullable=True)
    action_content = Column(Text, nullable=True)
    attachments = Column(Text, nullable=True, comment='附件列表，多个用逗号分隔')
    operator_id = Column(BigInteger, nullable=True)
    operator_name = Column(String(100), nullable=True)
    operator_dept_id = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
