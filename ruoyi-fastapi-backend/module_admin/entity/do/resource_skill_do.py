from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from config.database import Base


class ResourceSkill(Base):
    """
    资源技能关联表。
    """

    __tablename__ = 'resourceskill'
    __table_args__ = {'comment': '资源技能关联表，用于维护资源可执行技能/工序的绑定关系'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    resource_id = Column(String, nullable=False, comment='资源编码，对应 resource.name')
    skill_id = Column(String, nullable=False, comment='技能/工序编码，对应 skill.name')
    priority = Column(Integer, nullable=True, comment='优先级，值越小越优先')
    effective_start = Column(DateTime(timezone=True), nullable=True, comment='生效开始时间')
    effective_end = Column(DateTime(timezone=True), nullable=True, comment='生效结束时间')
    source = Column(String, nullable=True, comment='来源')
    lastmodified = Column(DateTime(timezone=True), nullable=False, default=datetime.now, comment='最后修改时间')
