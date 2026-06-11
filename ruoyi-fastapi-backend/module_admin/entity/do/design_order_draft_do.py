from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class DesignOrderDraft(Base):
    """Design upload draft waiting for supervisor approval."""

    __tablename__ = "design_order_draft"
    __table_args__ = {"comment": "Design upload draft before purchase request conversion"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="Primary key")
    draft_no = Column(String(50), nullable=False, unique=True, comment="Draft no")
    session_id = Column(BigInteger, nullable=True, comment="Design upload session ID")
    legacy_request_id = Column(BigInteger, nullable=True, comment="Legacy purchase request ID before migration")
    legacy_request_no = Column(String(50), nullable=True, comment="Legacy purchase request no before migration")
    mold_code = Column(String(100), nullable=True, comment="Mold code")
    sheet_type = Column(String(50), nullable=False, comment="Sheet type")
    file_name = Column(String(255), nullable=True, comment="Uploaded file name")
    parsed_payload_json = Column(Text, nullable=False, comment="Parsed preview rows JSON")
    tech_requirements_json = Column(Text, nullable=True, comment="Technical requirements JSON")
    design_order_type = Column(String(50), nullable=True, comment="Design upload business type")
    design_order_sub_type = Column(String(50), nullable=True, comment="Design upload business sub type")
    urgency_level = Column(String(20), nullable=True, comment="Urgency level")
    expected_date = Column(DateTime, nullable=True, comment="Expected arrival date")
    status = Column(String(32), nullable=False, default="pending", comment="pending/approved/rejected/converted")
    approval_user_id = Column(BigInteger, nullable=True, comment="Approval user ID")
    approval_user_name = Column(String(50), nullable=True, comment="Approval user name")
    approval_time = Column(DateTime, nullable=True, comment="Approval time")
    reject_reason = Column(Text, nullable=True, comment="Reject reason")
    converted_request_id = Column(BigInteger, nullable=True, comment="Converted purchase request ID")
    converted_request_no = Column(String(50), nullable=True, comment="Converted purchase request no")
    remark = Column(Text, nullable=True, comment="Remark")
    created_by = Column(BigInteger, nullable=True, comment="Created by")
    updated_by = Column(BigInteger, nullable=True, comment="Updated by")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="Created at")
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Deleted flag")
