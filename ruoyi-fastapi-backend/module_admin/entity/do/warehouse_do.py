from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Warehouse(Base):
    __tablename__ = 'warehouse'
    __table_args__ = {'comment': 'warehouse'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    warehouse_no = Column(String(50), nullable=False, unique=True, comment='warehouse no')
    warehouse_name = Column(String(100), nullable=False, comment='warehouse name')
    warehouse_type = Column(SmallInteger, nullable=True, default=1, comment='legacy warehouse type')
    warehouse_kind = Column(String(20), nullable=False, default='physical', comment='physical/virtual')
    business_scope = Column(String(30), nullable=False, default='general', comment='material/part/general')
    default_inventory_type = Column(String(30), nullable=True, comment='semi_finished/finished')
    location_enabled = Column(SmallInteger, nullable=False, default=1, comment='0-disabled, 1-enabled')
    is_system = Column(SmallInteger, nullable=False, default=0, comment='0-no, 1-yes')
    location = Column(String(200), nullable=True, comment='warehouse location')
    manager_id = Column(BigInteger, nullable=True, comment='manager id')
    manager_name = Column(String(50), nullable=True, comment='manager name')
    phone = Column(String(20), nullable=True, comment='phone')
    status = Column(SmallInteger, nullable=True, default=1, comment='0-disabled, 1-enabled')
    remark = Column(Text, nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='soft delete flag')
