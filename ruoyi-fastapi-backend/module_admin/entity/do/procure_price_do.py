from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class ProcureSteelPrice(Base):
    __tablename__ = 'procure_steel_price'
    __table_args__ = {'comment': 'procurement steel price'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    material_mark = Column(String(100), nullable=False, comment='steel material mark')
    material_name = Column(String(200), nullable=True, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    unit_price = Column(Numeric(18, 4), nullable=False, comment='unit price')
    unit = Column(String(20), nullable=True, default='kg', comment='unit')
    supplier_id = Column(BigInteger, nullable=True, comment='supplier id')
    supplier_code = Column(String(50), nullable=True, comment='supplier code')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    effective_status = Column(String(20), nullable=True, default='active', comment='effective status')
    approval_status = Column(String(20), nullable=True, default='approved', comment='approval status')
    effective_date = Column(DateTime, nullable=True, comment='effective date')
    expire_date = Column(DateTime, nullable=True, comment='expire date')
    remark = Column(Text, nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')


class ProcureHardwarePrice(Base):
    __tablename__ = 'procure_hardware_price'
    __table_args__ = {'comment': 'procurement hardware price'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    material_no = Column(String(100), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=False, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    brand = Column(String(100), nullable=True, comment='brand')
    unit_price = Column(Numeric(18, 4), nullable=False, comment='unit price')
    unit = Column(String(20), nullable=True, default='pcs', comment='unit')
    currency = Column(String(16), nullable=True, default='CNY', comment='currency')
    tax_rate = Column(Numeric(8, 2), nullable=True, default=13.00, comment='tax rate')
    tax_included = Column(SmallInteger, nullable=True, default=1, comment='tax included')
    supplier_id = Column(BigInteger, nullable=True, comment='supplier id')
    supplier_code = Column(String(50), nullable=True, comment='supplier code')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    effective_status = Column(String(20), nullable=True, default='active', comment='effective status')
    approval_status = Column(String(20), nullable=True, default='approved', comment='approval status')
    effective_date = Column(DateTime, nullable=True, comment='effective date')
    expire_date = Column(DateTime, nullable=True, comment='expire date')
    remark = Column(Text, nullable=True, comment='remark')
    source_type = Column(String(50), nullable=True, comment='source type')
    source_ref = Column(String(100), nullable=True, comment='source ref')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')


class ProcurePriceApproval(Base):
    __tablename__ = 'procure_price_approval'
    __table_args__ = {'comment': 'procurement price approval'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    price_type = Column(String(20), nullable=False, comment='steel or hardware')
    price_id = Column(BigInteger, nullable=True, comment='price id')
    action_type = Column(String(20), nullable=False, comment='create update disable')
    material_no = Column(String(100), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    supplier_id = Column(BigInteger, nullable=True, comment='supplier id')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    before_price = Column(Numeric(18, 4), nullable=True, comment='before price')
    after_price = Column(Numeric(18, 4), nullable=True, comment='after price')
    status = Column(String(20), nullable=True, default='pending', comment='approval status')
    apply_reason = Column(Text, nullable=True, comment='apply reason')
    approval_comment = Column(Text, nullable=True, comment='approval comment')
    applied_by = Column(BigInteger, nullable=True, comment='applied by')
    applied_at = Column(DateTime, nullable=True, default=datetime.now, comment='applied at')
    approved_by = Column(BigInteger, nullable=True, comment='approved by')
    approved_at = Column(DateTime, nullable=True, comment='approved at')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='is deleted')
