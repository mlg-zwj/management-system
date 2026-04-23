from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class MaterialSupplier(Base):
    __tablename__ = 'material_supplier'
    __table_args__ = {'comment': 'material supplier relation'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_requirement_id = Column(BigInteger, nullable=True, comment='material requirement id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    supplier_id = Column(BigInteger, nullable=False, comment='supplier id')
    supplier_name = Column(String(200), nullable=False, comment='supplier name')
    is_default = Column(SmallInteger, nullable=True, default=0, comment='is default supplier')
    priority = Column(Integer, nullable=True, default=100, comment='priority')
    unit_price = Column(Numeric(18, 4), nullable=True, comment='purchase unit price')
    lead_days = Column(Integer, nullable=True, comment='lead days')
    min_order_qty = Column(Numeric(18, 3), nullable=True, comment='min order quantity')
    status = Column(String(20), nullable=True, default='active', comment='status')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
