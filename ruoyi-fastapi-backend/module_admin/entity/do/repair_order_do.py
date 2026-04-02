from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class RepairOrder(Base):
    """
    Repair order main table.
    """

    __tablename__ = 'repair_order'
    __table_args__ = {'comment': 'Repair order main table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    repair_no = Column(String(50), nullable=False, unique=True, comment='Repair order number')
    target_level = Column(SmallInteger, nullable=False, comment='1-project 2-mold 3-part')
    project_id = Column(BigInteger, nullable=False, comment='Project id')
    mold_id = Column(BigInteger, nullable=True, comment='Mold id')
    part_id = Column(BigInteger, nullable=True, comment='Part id')
    process_id = Column(String(50), nullable=True, comment='Process id')
    operation_id = Column(BigInteger, nullable=True, comment='Operation id')
    source_type = Column(String(30), nullable=True, comment='Source type')
    source_id = Column(BigInteger, nullable=True, comment='Source id')
    abnormal_stage = Column(SmallInteger, nullable=False, comment='Abnormal stage')
    abnormal_type = Column(String(100), nullable=True, comment='Abnormal type')
    abnormal_desc = Column(Text, nullable=False, comment='Abnormal description')
    evidence_files = Column(Text, nullable=True, comment='Evidence files')
    priority = Column(SmallInteger, nullable=True, default=1, comment='Priority')
    repair_level = Column(SmallInteger, nullable=True, default=1, comment='Repair level')
    status = Column(SmallInteger, nullable=True, default=1, comment='Repair workflow status')
    flow_type = Column(String(50), nullable=True, comment='Flow type')
    current_node = Column(String(50), nullable=True, comment='Current node')
    overdue_level = Column(SmallInteger, nullable=True, default=0, comment='Overdue level')
    responsible_dept_id = Column(BigInteger, nullable=True, comment='Responsible dept id')
    responsible_user_id = Column(BigInteger, nullable=True, comment='Responsible user id')
    assist_dept_ids = Column(String(500), nullable=True, comment='Assist dept ids')
    submit_time = Column(DateTime, nullable=True, comment='Submit time')
    plan_deadline = Column(DateTime, nullable=True, comment='Plan deadline')
    actual_finish_time = Column(DateTime, nullable=True, comment='Actual finish time')
    accept_time = Column(DateTime, nullable=True, comment='Accept time')
    is_schedule_locked = Column(SmallInteger, nullable=True, default=0, comment='Schedule lock flag')
    schedule_handle_type = Column(SmallInteger, nullable=True, comment='Schedule handle type')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='Design change impact flag')
    design_change_impact_note = Column(Text, nullable=True, comment='Design change impact note')
    remark = Column(Text, nullable=True, comment='Remark')
    close_reason = Column(String(500), nullable=True, comment='Close reason')
    closed_at = Column(DateTime, nullable=True, comment='Closed at')
    archived_at = Column(DateTime, nullable=True, comment='Archived at')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='Updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='Soft delete flag')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
