from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class ProductionPreplanOrder(Base):
    """Production preplan order entity."""

    __tablename__ = "production_preplan_order"
    __table_args__ = {"comment": "Production preplan order"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="ID")
    preplan_no = Column(String(50), nullable=False, unique=True, comment="Preplan order number")
    project_id = Column(BigInteger, nullable=True, comment="Project ID")
    project_no = Column(String(50), nullable=True, comment="Project number")
    mold_id = Column(BigInteger, nullable=True, comment="Mold ID")
    mold_no = Column(String(50), nullable=True, comment="Mold number")
    mold_name = Column(String(200), nullable=True, comment="Mold name")
    part_id = Column(BigInteger, nullable=True, comment="Part ID")
    part_no = Column(String(50), nullable=True, comment="Part number")
    part_name = Column(String(200), nullable=True, comment="Part name")
    quantity = Column(Numeric(10, 3), nullable=False, default=0, comment="Planned quantity")
    process_id = Column(BigInteger, nullable=True, comment="Process ID")
    process_name = Column(String(200), nullable=True, comment="Process name")
    plan_hours = Column(Numeric(10, 2), nullable=True, comment="Plan hours")
    reserve_hours = Column(Numeric(10, 2), nullable=True, comment="Reserve hours")
    planned_due_time = Column(DateTime, nullable=True, comment="Planned due time")
    material_status = Column(String(32), nullable=False, default="pending_material", comment="Material status")
    material_eta = Column(DateTime, nullable=True, comment="Material ETA")
    material_arrival_at = Column(DateTime, nullable=True, comment="Material arrival time")
    status = Column(String(32), nullable=False, default="pending_material", comment="Preplan order status")
    converted_work_order_id = Column(BigInteger, nullable=True, comment="Converted work order ID")
    converted_work_order_no = Column(String(50), nullable=True, comment="Converted work order number")
    remote_demand_name = Column(String(100), nullable=True, comment="Remote demand name")
    remote_sync_status = Column(String(32), nullable=True, comment="Remote sync status")
    remote_sync_message = Column(Text, nullable=True, comment="Remote sync message")
    last_synced_at = Column(DateTime, nullable=True, comment="Last remote sync time")
    scheduling_session_id = Column(String(64), nullable=True, comment="Scheduling preplan session ID")
    scheduling_session_code = Column(String(64), nullable=True, comment="Scheduling preplan session code")
    scheduling_decision = Column(String(32), nullable=True, comment="Scheduling decision")
    capacity_status = Column(String(32), nullable=True, comment="Capacity decision status")
    outsource_decision_status = Column(String(32), nullable=True, comment="Outsource decision status")
    outsource_suggestion_count = Column(Integer, nullable=True, comment="Outsource suggestion count")
    mandatory_outsource_count = Column(Integer, nullable=True, comment="Mandatory outsource count")
    promotable_task_count = Column(Integer, nullable=True, comment="Promotable internal task count")
    scheduling_decision_summary = Column(Text, nullable=True, comment="Scheduling decision summary")
    scheduling_decision_payload = Column(Text, nullable=True, comment="Scheduling decision payload")
    scheduling_decision_at = Column(DateTime, nullable=True, comment="Scheduling decision time")
    discard_reason = Column(Text, nullable=True, comment="Discard reason")
    remark = Column(Text, nullable=True, comment="Remark")
    created_by = Column(BigInteger, nullable=True, comment="Created by")
    updated_by = Column(BigInteger, nullable=True, comment="Updated by")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="Created at")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Soft delete flag")
