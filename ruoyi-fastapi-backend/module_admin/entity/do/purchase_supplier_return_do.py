from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseSupplierReturn(Base):
    """Supplier return header created from a confirmed material inbound."""

    __tablename__ = 'purchase_supplier_return'
    __table_args__ = {'comment': 'supplier return header'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    return_no = Column(String(50), nullable=False, unique=True, comment='return no')
    inbound_id = Column(BigInteger, nullable=False, comment='source inbound id')
    inbound_no = Column(String(50), nullable=True, comment='source inbound no')
    order_id = Column(BigInteger, nullable=True, comment='purchase order id')
    order_no = Column(String(50), nullable=True, comment='purchase order no')
    supplier_id = Column(BigInteger, nullable=True, comment='supplier id')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    status = Column(String(30), nullable=False, default='confirmed', comment='status')
    returned_at = Column(DateTime, nullable=True, comment='returned at')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='soft delete flag')


class PurchaseSupplierReturnDetail(Base):
    """Supplier return detail linked to one inbound detail and material batch."""

    __tablename__ = 'purchase_supplier_return_detail'
    __table_args__ = {'comment': 'supplier return detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    return_id = Column(BigInteger, nullable=False, comment='return header id')
    inbound_id = Column(BigInteger, nullable=False, comment='source inbound id')
    inbound_detail_id = Column(BigInteger, nullable=False, comment='source inbound detail id')
    material_batch_id = Column(BigInteger, nullable=True, comment='material batch id')
    batch_no = Column(String(50), nullable=True, comment='batch no')
    supplier_delivery_id = Column(BigInteger, nullable=True, comment='supplier delivery id')
    supplier_delivery_detail_id = Column(BigInteger, nullable=True, comment='supplier delivery detail id')
    order_id = Column(BigInteger, nullable=True, comment='purchase order id')
    order_no = Column(String(50), nullable=True, comment='purchase order no')
    order_detail_id = Column(BigInteger, nullable=True, comment='purchase order detail id')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    unit = Column(String(20), nullable=True, comment='unit')
    inbound_qty = Column(Numeric(12, 3), nullable=False, default=0, comment='source inbound qty')
    return_qty = Column(Numeric(12, 3), nullable=False, default=0, comment='return qty')
    reissued_qty = Column(Numeric(12, 3), nullable=False, default=0, comment='reissued qty')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='unit price')
    mold_id = Column(BigInteger, nullable=True, comment='mold id')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    part_id = Column(BigInteger, nullable=True, comment='part id')
    part_name = Column(String(100), nullable=True, comment='part name')
    warehouse = Column(String(100), nullable=True, comment='warehouse')
    reason = Column(String(500), nullable=True, comment='return reason')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='updated at')
