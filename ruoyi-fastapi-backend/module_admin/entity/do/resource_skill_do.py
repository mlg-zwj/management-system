from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from config.database import Base


class ResourceSkill(Base):
    """
    Resource-skill relation table.
    """

    __tablename__ = 'resourceskill'

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment='id')
    resource_id = Column(String, nullable=False, comment='resource id')
    skill_id = Column(String, nullable=False, comment='skill id')
    priority = Column(Integer, nullable=True, comment='priority')
    effective_start = Column(DateTime(timezone=True), nullable=True, comment='effective start')
    effective_end = Column(DateTime(timezone=True), nullable=True, comment='effective end')
    source = Column(String, nullable=True, comment='source')
    lastmodified = Column(DateTime(timezone=True), nullable=False, default=datetime.now, comment='last modified')
