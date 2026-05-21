from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Numeric, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PurchaseRequest(Base):
    """
    Purchase request header table.
    """

    __tablename__ = "purchase_request"
    __table_args__ = {"comment": "Purchase request header"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="Primary key")
    request_no = Column(String(50), nullable=False, unique=True, comment="Purchase request no")
    request_type = Column(SmallInteger, nullable=True, default=1, comment="Request type")
    title = Column(String(200), nullable=True, comment="Purchase request title")
    total_amount = Column(Numeric(12, 2), nullable=True, default=0, comment="Total amount")
    status = Column(SmallInteger, nullable=True, default=0, comment="Status")
    applicant_id = Column(BigInteger, nullable=True, comment="Applicant ID")
    applicant_name = Column(String(50), nullable=True, comment="Applicant name")
    department = Column(String(100), nullable=True, comment="Department")
    expected_date = Column(DateTime, nullable=True, comment="Expected arrival date")
    approval_id = Column(BigInteger, nullable=True, comment="Approval user ID")
    approval_name = Column(String(50), nullable=True, comment="Approval user name")
    approval_time = Column(DateTime, nullable=True, comment="Approval time")
    workflow_instance_id = Column(BigInteger, nullable=True, comment="Workflow instance ID")
    approval_status = Column(String(32), nullable=True, comment="Approval status")
    approval_comment = Column(Text, nullable=True, comment="Latest approval comment")
    last_approval_time = Column(DateTime, nullable=True, comment="Latest approval action time")
    current_stage_code = Column(String(32), nullable=True, comment="Unified current stage code")
    stage_snapshot = Column(JSONB, nullable=True, comment="Unified stage snapshot")
    abnormal_flag = Column(Boolean, nullable=True, default=False, comment="Whether abnormal")
    abnormal_reason = Column(String(100), nullable=True, comment="Abnormal reason")
    abnormal_note = Column(Text, nullable=True, comment="Abnormal note")
    source_system = Column(String(50), nullable=True, comment="Source system")
    source_type = Column(String(50), nullable=True, comment="Source type")
    change_reason_type = Column(String(50), nullable=True, comment="Change reason type")
    change_reason_sub_type = Column(String(50), nullable=True, comment="Change reason sub type")
    change_reason_text = Column(String(500), nullable=True, comment="Change reason text")
    design_order_type = Column(String(50), nullable=True, comment="Design upload business type")
    urgency_level = Column(String(20), nullable=True, comment="Urgency level")
    source_file_name = Column(String(255), nullable=True, comment="Source file name")
    tech_requirements = Column(JSONB, nullable=True, comment="Technical requirements snapshot at import time")
    remark = Column(Text, nullable=True, comment="Remark")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="Created at")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Deleted flag")
    created_by = Column(BigInteger, nullable=True, comment="Created by")
    updated_by = Column(BigInteger, nullable=True, comment="Updated by")
