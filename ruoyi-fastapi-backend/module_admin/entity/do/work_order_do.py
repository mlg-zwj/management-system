from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class WorkOrder(Base):
    """Work order entity."""

    __tablename__ = "work_order"
    __table_args__ = {"comment": "Work order"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="ID")
    order_no = Column(String(50), nullable=False, comment="Work order number")
    project_no = Column(String(50), nullable=True, comment="Project number")
    schedule_id = Column(BigInteger, nullable=True, comment="Schedule ID")
    schedule_no = Column(String(50), nullable=True, comment="Schedule number")
    mold_id = Column(BigInteger, nullable=True, comment="Mold ID")
    mold_no = Column(String(50), nullable=True, comment="Mold number")
    mold_name = Column(String(200), nullable=True, comment="Mold name")
    part_id = Column(BigInteger, nullable=True, comment="Part ID")
    part_no = Column(String(50), nullable=True, comment="Part number")
    part_name = Column(String(100), nullable=True, comment="Part name")
    process_id = Column(BigInteger, nullable=True, comment="Process ID")
    process_name = Column(String(200), nullable=True, comment="Process name")
    operation_id = Column(BigInteger, nullable=True, comment="Operation ID")
    operation_no = Column(String(50), nullable=True, comment="Operation number")
    operation_name = Column(String(200), nullable=True, comment="Operation name")
    operation_sequence = Column(Integer, nullable=True, comment="Operation sequence")
    plan_quantity = Column(Numeric(10, 3), nullable=True, comment="Planned quantity")
    completed_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Completed quantity")
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Qualified quantity")
    unqualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Unqualified quantity")
    status = Column(
        SmallInteger,
        nullable=True,
        default=0,
        comment="执行状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已关闭，5-待质检",
    )
    priority = Column(SmallInteger, nullable=True, default=0, comment="Priority")
    plan_start_time = Column(DateTime, nullable=True, comment="Planned start time")
    plan_end_time = Column(DateTime, nullable=True, comment="Planned end time")
    actual_start_time = Column(DateTime, nullable=True, comment="Actual start time")
    actual_end_time = Column(DateTime, nullable=True, comment="Actual end time")
    plan_hours = Column(Numeric(10, 2), nullable=True, comment="Planned processing hours")
    reserve_hours = Column(Numeric(10, 2), nullable=True, comment="Reserve hours")
    actual_hours = Column(Numeric(10, 2), nullable=True, comment="Actual hours")
    required_end_time = Column(DateTime, nullable=True, comment="Required end time")
    progress = Column(SmallInteger, nullable=True, default=0, comment="Progress")
    source_type = Column(String(30), nullable=True, default="part_process", comment="Source type")
    schedule_status = Column(SmallInteger, nullable=True, default=0, comment="Schedule status")
    conflict_flag = Column(SmallInteger, nullable=True, default=0, comment="Conflict flag")
    conflict_reason = Column(Text, nullable=True, comment="Conflict reason")
    schedule_feedback_time = Column(DateTime, nullable=True, comment="Schedule feedback time")
    bom_version = Column(String(50), nullable=True, comment="BOM version")
    abnormal_status = Column(SmallInteger, nullable=True, default=0, comment="Abnormal status")
    repair_order_id = Column(BigInteger, nullable=True, comment="Repair order ID")
    repair_order_no = Column(String(50), nullable=True, comment="Repair order number")
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment="Design change impact flag")
    design_change_impact_note = Column(Text, nullable=True, comment="Design change impact note")
    is_rework_order = Column(SmallInteger, nullable=True, default=0, comment="Is rework order")
    parent_order_id = Column(BigInteger, nullable=True, comment="Parent order ID")
    parent_order_no = Column(String(50), nullable=True, comment="Parent order number")
    rework_order_count = Column(Integer, nullable=True, default=0, comment="Rework order count")
    rework_completed_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Rework completed quantity")
    rework_qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Rework qualified quantity")
    rework_unqualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Rework unqualified quantity")
    reschedule_request_status = Column(SmallInteger, nullable=True, default=0, comment="Reschedule request status")
    reschedule_request_reason = Column(Text, nullable=True, comment="Reschedule request reason")
    reschedule_request_time = Column(DateTime, nullable=True, comment="Reschedule request time")
    reschedule_processed_time = Column(DateTime, nullable=True, comment="Reschedule processed time")
    reschedule_processed_note = Column(Text, nullable=True, comment="Reschedule processed note")
    remark = Column(Text, nullable=True, comment="Remark")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="Created at")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Soft delete flag")
    created_by = Column(BigInteger, nullable=True, comment="Created by")
    updated_by = Column(BigInteger, nullable=True, comment="Updated by")
