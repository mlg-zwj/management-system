from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class ScheduleTriggerEvent(Base):
    """排产触发事件表。"""

    __tablename__ = 'schedule_trigger_event'
    __table_args__ = {'comment': '排产触发事件表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    event_type = Column(String(50), nullable=False, comment='事件类型')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    source_type = Column(String(50), nullable=True, comment='来源类型')
    source_id = Column(BigInteger, nullable=True, comment='来源单据ID')
    source_no = Column(String(50), nullable=True, comment='来源单据编号')
    status = Column(String(20), nullable=True, default='pending', comment='状态：pending/handled/ignored')
    remark = Column(Text, nullable=True, comment='说明')
    handled_by = Column(BigInteger, nullable=True, comment='处理人')
    handled_at = Column(DateTime, nullable=True, comment='处理时间')
    handled_remark = Column(Text, nullable=True, comment='处理说明')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
