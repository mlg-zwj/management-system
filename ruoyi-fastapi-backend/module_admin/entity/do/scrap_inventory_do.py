from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class ScrapInventory(Base):
    """Scrap material inventory."""

    __tablename__ = 'scrap_inventory'
    __table_args__ = {'comment': 'scrap material inventory'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    scrap_no = Column(String(50), nullable=False, unique=True, comment='scrap inventory no')
    scrap_category = Column(String(50), nullable=False, comment='steel_scrap/hardware_scrap')
    material_category = Column(String(50), nullable=False, comment='steel_plate/hardware_standard')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(100), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=False, comment='material name')
    material_mark = Column(String(100), nullable=True, comment='material mark')
    specification = Column(String(200), nullable=True, comment='specification')
    length = Column(Numeric(10, 3), nullable=True, comment='length mm')
    width = Column(Numeric(10, 3), nullable=True, comment='width mm')
    height = Column(Numeric(10, 3), nullable=True, comment='height mm')
    weight = Column(Numeric(10, 3), nullable=True, comment='weight kg')
    unit = Column(String(20), nullable=True, comment='unit')
    quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='total quantity')
    available_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='available quantity')
    reserved_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='reserved quantity')
    used_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='used quantity')
    source_batch_id = Column(BigInteger, nullable=True, comment='source material batch id')
    source_batch_no = Column(String(50), nullable=True, comment='source material batch no')
    source_inbound_detail_id = Column(BigInteger, nullable=True, comment='source inbound detail id')
    warehouse = Column(String(100), nullable=True, comment='warehouse')
    location = Column(String(100), nullable=True, comment='location')
    status = Column(String(20), nullable=False, default='available', comment='available/reserved/used/depleted/disabled')
    remark = Column(Text, nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=False, default=0, comment='soft delete flag')
