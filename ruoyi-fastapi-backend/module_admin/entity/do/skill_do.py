from datetime import datetime

from sqlalchemy import Column, DateTime, String

from config.database import Base


class Skill(Base):
    """
    Skill dictionary table.
    """

    __tablename__ = 'skill'

    name = Column(String, primary_key=True, nullable=False, comment='skill code')
    source = Column(String, nullable=True, comment='source')
    lastmodified = Column(DateTime(timezone=True), nullable=False, default=datetime.now, comment='last modified')
