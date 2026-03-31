from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, Date, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class ProductionSchedule(Base):
    __tablename__ = 'production_schedule'
    __table_args__ = {'comment': '排产计划表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    schedule_no = Column(String(50), nullable=False, unique=True, comment='排产单号')
    schedule_date = Column(Date, nullable=False, comment='排产日期')
    schedule_time = Column(DateTime, nullable=False, comment='排产时间点')
    status = Column(String(20), nullable=True, default='draft', comment='状态')
    total_molds = Column(Integer, nullable=True, default=0, comment='模具总数')
    total_hours = Column(Numeric(10, 2), nullable=True, default=0, comment='总工时')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')


class ProductionScheduleDetail(Base):
    __tablename__ = 'production_schedule_detail'
    __table_args__ = {'comment': '排产明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    schedule_id = Column(BigInteger, nullable=False, comment='排产计划ID')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID')
    operation_name = Column(String(200), nullable=True, comment='工序名称')
    equipment_id = Column(BigInteger, nullable=True, comment='分配设备ID')
    equipment_name = Column(String(200), nullable=True, comment='分配设备名称')
    priority = Column(Integer, nullable=True, default=0, comment='优先级')
    planned_start_time = Column(DateTime, nullable=True, comment='计划开始时间')
    planned_end_time = Column(DateTime, nullable=True, comment='计划结束时间')
    actual_start_time = Column(DateTime, nullable=True, comment='实际开始时间')
    actual_end_time = Column(DateTime, nullable=True, comment='实际结束时间')
    status = Column(String(20), nullable=True, default='pending', comment='状态')
    hours = Column(Numeric(10, 2), nullable=True, comment='工时')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
