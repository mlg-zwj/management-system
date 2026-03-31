from datetime import datetime
from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text
from config.database import Base

class ProcessOperation(Base):
    """
    工艺-工序关联表
    """
    __tablename__ = "process_operation"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment='主键')
    process_id = Column(BigInteger, nullable=False, comment='工艺ID（外键→process）')
    operation_id = Column(BigInteger, nullable=False, comment='工序ID（外键→operation）')
    sequence = Column(Integer, nullable=True, default=0, comment='工序顺序（1,2,3...）')
    hours = Column(Numeric(10, 2), nullable=True, comment='该工序在此工艺中的工时(小时)')
    is_outsourceable = Column(SmallInteger, nullable=True, default=0, comment='是否可委外：0-否 1-是')
    workstation = Column(String(50), nullable=True, comment='工作中心/工位')
    equipment_type_id = Column(BigInteger, nullable=True, comment='设备类型ID（外键→equipment_type）')
    jigs_tools = Column(String(200), nullable=True, comment='工装夹具')
    quality_std = Column(Text, nullable=True, comment='质量标准')
    description = Column(Text, nullable=True, comment='描述')
    created_at = Column(DateTime, nullable=True, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
