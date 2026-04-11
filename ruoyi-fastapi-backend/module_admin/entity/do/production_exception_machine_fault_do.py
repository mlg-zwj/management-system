from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text

from config.database import Base


class ProductionExceptionMachineFault(Base):
    """
    机台故障异常明细表
    """

    __tablename__ = 'production_exception_machine_fault'
    __table_args__ = {'comment': '机台故障异常明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    exception_id = Column(Integer, nullable=False, unique=True, comment='异常主表ID')
    resource_id = Column(String, nullable=False, comment='主资源ID')
    resource_name = Column(String(200), nullable=True, comment='主资源名称')
    fault_start_time = Column(DateTime, nullable=False, comment='故障开始时间')
    fault_end_time = Column(DateTime, nullable=False, comment='故障结束时间')
    downtime_minutes = Column(Integer, nullable=True, comment='停机时长（分钟）')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
