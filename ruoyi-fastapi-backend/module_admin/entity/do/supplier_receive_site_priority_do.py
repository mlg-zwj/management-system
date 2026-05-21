from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class SupplierReceiveSitePriority(Base):
    __tablename__ = 'supplier_receive_site_priority'
    __table_args__ = {'comment': 'supplier receive site priority table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    supplier_id = Column(BigInteger, nullable=False, comment='supplier id')
    receive_site_id = Column(BigInteger, nullable=False, comment='receive site id')
    priority_level = Column(Integer, nullable=False, default=9, comment='priority level')
    priority_type = Column(String(50), nullable=False, default='normal', comment='priority type')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
