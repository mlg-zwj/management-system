from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class ProcessOperation(Base):
    """Process to operation relation."""

    __tablename__ = "process_operation"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="ID")
    process_id = Column(BigInteger, nullable=False, comment="Process ID")
    operation_id = Column(BigInteger, nullable=False, comment="Operation ID")
    sequence = Column(Integer, nullable=True, default=0, comment="Sequence")
    hours = Column(Numeric(10, 2), nullable=True, comment="Processing hours")
    base_hours = Column(Numeric(10, 2), nullable=True, comment="Processing hours before allowance factor")
    hour_factor = Column(Numeric(10, 4), nullable=True, comment="Allowance factor")
    reserve_hours = Column(Numeric(10, 2), nullable=True, comment="Reserve hours")
    is_outsourceable = Column(SmallInteger, nullable=True, default=0, comment="Outsourceable")
    workstation = Column(String(50), nullable=True, comment="Workstation")
    equipment_type_id = Column(BigInteger, nullable=True, comment="Equipment type ID")
    jigs_tools = Column(String(200), nullable=True, comment="Jigs and tools")
    quality_std = Column(Text, nullable=True, comment="Quality standard")
    description = Column(Text, nullable=True, comment="Description")
    created_at = Column(DateTime, nullable=True, comment="Created at")
    updated_at = Column(DateTime, nullable=True, comment="Updated at")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="Soft delete flag")
