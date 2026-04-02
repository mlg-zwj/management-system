from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class ProductionSchedule(Base):
    __tablename__ = 'production_schedule'
    __table_args__ = {'comment': 'production schedule'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    schedule_no = Column(String(50), nullable=False, unique=True, comment='schedule no')
    schedule_date = Column(Date, nullable=False, comment='schedule date')
    schedule_time = Column(DateTime, nullable=False, comment='schedule time')
    status = Column(String(20), nullable=True, default='draft', comment='status')
    total_molds = Column(Integer, nullable=True, default=0, comment='total molds')
    total_hours = Column(Numeric(10, 2), nullable=True, default=0, comment='total hours')
    remark = Column(Text, nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')


class ProductionScheduleDetail(Base):
    __tablename__ = 'production_schedule_detail'
    __table_args__ = {'comment': 'production schedule detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    schedule_id = Column(BigInteger, nullable=False, comment='schedule id')
    mold_id = Column(BigInteger, nullable=False, comment='mold id')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    mold_name = Column(String(200), nullable=True, comment='mold name')
    part_id = Column(BigInteger, nullable=True, comment='part id')
    part_no = Column(String(50), nullable=True, comment='part no')
    part_name = Column(String(100), nullable=True, comment='part name')
    process_id = Column(BigInteger, nullable=True, comment='process id')
    process_name = Column(String(200), nullable=True, comment='process name')
    operation_id = Column(BigInteger, nullable=True, comment='operation id')
    operation_name = Column(String(200), nullable=True, comment='operation name')
    equipment_id = Column(BigInteger, nullable=True, comment='equipment id')
    equipment_name = Column(String(200), nullable=True, comment='equipment name')
    worker_id = Column(BigInteger, nullable=True, comment='worker id')
    worker_name = Column(String(50), nullable=True, comment='worker name')
    priority = Column(Integer, nullable=True, default=0, comment='priority')
    planned_start_time = Column(DateTime, nullable=True, comment='planned start time')
    planned_end_time = Column(DateTime, nullable=True, comment='planned end time')
    actual_start_time = Column(DateTime, nullable=True, comment='actual start time')
    actual_end_time = Column(DateTime, nullable=True, comment='actual end time')
    status = Column(String(20), nullable=True, default='pending', comment='status')
    hours = Column(Numeric(10, 2), nullable=True, comment='hours')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='design change impact flag')
    design_change_impact_note = Column(Text, nullable=True, comment='design change impact note')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')
