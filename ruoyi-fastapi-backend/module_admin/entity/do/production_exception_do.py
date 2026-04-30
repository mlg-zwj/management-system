from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, Numeric, String, Text

from config.database import Base


class ProductionException(Base):
    """Production exception snapshot."""

    __tablename__ = 'production_exception'
    __table_args__ = {'comment': '生产异常记录表'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    type = Column(String(64), nullable=True, comment='异常类型')
    level = Column(String(32), nullable=True, comment='严重程度')
    work_id = Column(String(50), nullable=True, comment='工单')
    part_id = Column(String(100), nullable=True, comment='零件')
    affected_resource = Column(String(300), nullable=True, comment='影响资源/工序')
    description = Column(Text, nullable=True, comment='异常描述')
    est_hours = Column(Numeric, nullable=True, comment='预计处理工时')
    handle_type = Column(String(32), nullable=True, comment='处理类型')
    status = Column(String(32), nullable=True, comment='异常状态')
    handler = Column(String(100), nullable=True, comment='处理人')
    resolution = Column(Text, nullable=True, comment='处理说明')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='上报时间')
    closed_at = Column(DateTime, nullable=True, comment='关闭时间')
    source = Column(String(20), nullable=True, comment='来源')
    lastmodified = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='最后更新时间')
