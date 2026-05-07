from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, String, Text

from config.database import Base


class ProductionException(Base):
    """Production exception snapshot."""

    __tablename__ = 'production_exception'
    __table_args__ = {'comment': 'production exception'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    type = Column(String(64), nullable=True, comment='exception type')
    level = Column(String(32), nullable=True, comment='severity level')
    work_order_id = Column(BigInteger, nullable=True, comment='work order id')
    work_id = Column(String(50), nullable=True, comment='work order no')
    part_id = Column(String(100), nullable=True, comment='part no')
    affected_resource = Column(String(300), nullable=True, comment='affected resource')
    description = Column(Text, nullable=True, comment='description')
    est_hours = Column(Numeric, nullable=True, comment='estimated hours')
    handle_type = Column(String(32), nullable=True, comment='handle type')
    status = Column(String(32), nullable=True, comment='status')
    handler = Column(String(100), nullable=True, comment='handler')
    resolution = Column(Text, nullable=True, comment='resolution')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    closed_at = Column(DateTime, nullable=True, comment='closed at')
    source = Column(String(20), nullable=True, comment='source')
    lastmodified = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='last modified')
