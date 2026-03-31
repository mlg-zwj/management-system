from datetime import datetime, time

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text, Time, Integer
from config.database import Base


class EquipmentTimeWindow(Base):
    """
    设备可用时间窗表
    """
    __tablename__ = 'equipment_time_window'
    __table_args__ = {'comment': '设备可用时间窗表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    equipment_id = Column(BigInteger, nullable=False, comment='设备ID')
    start_time = Column(Time, nullable=False, comment='开始时间')
    end_time = Column(Time, nullable=False, comment='结束时间')
    time_window_type = Column(String(50), nullable=True, comment='时间窗类型：正常班次/加班等')
    weekday = Column(Integer, nullable=True, comment='星期几（1-7，1=周一）')
    description = Column(Text, nullable=True, comment='描述')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
