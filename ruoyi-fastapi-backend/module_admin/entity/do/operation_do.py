from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Operation(Base):
    """
    工序表
    """

    __tablename__ = 'operation'

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment='主键')
    operation_no = Column(String(50), nullable=False, comment='工序编号')
    operation_name = Column(String(200), nullable=False, comment='工序名称')
    process_id = Column(String(50), nullable=True, comment='工艺编号')
    hours = Column(Numeric(10, 2), nullable=True, comment='工时(小时)')
    is_outsourceable = Column(SmallInteger, nullable=True, default=0, comment='是否可委外（0-否，1-是）')
    workstation = Column(String(50), nullable=True, comment='工作中心/工位')
    equipment_code = Column(String(50), nullable=True, comment='设备编码')
    quality_std = Column(Text, nullable=True, comment='质量标准')
    description = Column(Text, nullable=True, comment='工序描述')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    price_per_hour = Column(Numeric(10, 2), nullable=True, comment='单价/小时')
