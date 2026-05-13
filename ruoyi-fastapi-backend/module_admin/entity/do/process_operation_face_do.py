from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String

from config.database import Base


class ProcessOperationFace(Base):
    """Face-level details for a process operation."""

    __tablename__ = "process_operation_face"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="ID")
    process_operation_id = Column(BigInteger, nullable=False, comment="Process operation ID")
    face_code = Column(String(10), nullable=False, comment="Face code")
    face_name = Column(String(50), nullable=True, comment="Face name")
    sequence = Column(Integer, nullable=True, default=0, comment="Sequence")
    plan_hours = Column(Numeric(10, 2), nullable=True, comment="Face processing hours")
    base_plan_hours = Column(Numeric(10, 2), nullable=True, comment="Face processing hours before allowance factor")
    hour_factor = Column(Numeric(10, 4), nullable=True, comment="Allowance factor")
    reserve_hours = Column(Numeric(10, 2), nullable=True, comment="Face reserve hours")
    requires_program_sheet = Column(SmallInteger, nullable=True, default=0, comment="Requires program sheet")
    program_requirement_code = Column(String(30), nullable=True, comment="Program requirement code")
    remark = Column(String(500), nullable=True, comment="Remark")
    created_at = Column(DateTime, nullable=True, comment="Created at")
    updated_at = Column(DateTime, nullable=True, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Soft delete flag")
