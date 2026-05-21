from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Partner(Base):
    __tablename__ = 'partner'
    __table_args__ = {'comment': 'partner table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    partner_code = Column(String(50), nullable=False, unique=True, comment='partner code')
    partner_name = Column(String(200), nullable=False, comment='partner name')
    partner_type = Column(SmallInteger, nullable=False, comment='partner type')
    category_name = Column(String(100), nullable=True, comment='supplier category')
    region_name = Column(String(100), nullable=True, comment='supplier region')
    province_code = Column(String(50), nullable=True, comment='province code')
    city_code = Column(String(50), nullable=True, comment='city code')
    district_code = Column(String(50), nullable=True, comment='district code')
    address = Column(String(500), nullable=True, comment='detail address')
    priority = Column(BigInteger, nullable=True, default=100, comment='supplier priority')
    contact_name = Column(String(100), nullable=True, comment='contact name')
    contact_phone = Column(String(30), nullable=True, comment='contact phone')
    payment_terms = Column(String(50), nullable=True, comment='payment terms')
    status = Column(String(20), nullable=False, default='active', comment='status')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
