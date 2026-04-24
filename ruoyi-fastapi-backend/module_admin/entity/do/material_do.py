from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Material(Base):
    __tablename__ = 'material'
    __table_args__ = {'comment': '??????'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='??')
    material_no = Column(String(50), nullable=False, unique=True, comment='????')
    material_name = Column(String(200), nullable=False, comment='????')
    category = Column(String(50), nullable=True, comment='????????')
    material_type = Column(String(50), nullable=True, comment='????')
    material_category = Column(String(50), nullable=True, comment='????')
    inventory_mode = Column(String(50), nullable=True, comment='??????')
    ownership_mode = Column(String(50), nullable=True, comment='????????')
    is_standard = Column(SmallInteger, nullable=True, default=1, comment='???????')
    mold_id = Column(BigInteger, nullable=True, comment='????ID')
    part_id = Column(BigInteger, nullable=True, comment='??ID')
    inventory_identity_key = Column(String(300), nullable=True, comment='?????')
    dimension_control_mode = Column(String(50), nullable=True, comment='??????')
    density = Column(Numeric(10, 4), nullable=True, comment='??')
    specification = Column(String(100), nullable=True, comment='????')
    unit = Column(String(20), nullable=True, comment='????')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='??')
    stock_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='????')
    safety_stock = Column(Numeric(10, 3), nullable=True, default=0, comment='????')
    supplier_id = Column(BigInteger, nullable=True, comment='?????ID')
    supplier_name = Column(String(100), nullable=True, comment='???????')
    remark = Column(Text, nullable=True, comment='??')
    created_by = Column(BigInteger, nullable=True, comment='???')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='????')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='????')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='?????')
