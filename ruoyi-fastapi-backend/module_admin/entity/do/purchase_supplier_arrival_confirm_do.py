from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseSupplierArrivalConfirm(Base):
    __tablename__ = 'purchase_supplier_arrival_confirm'
    __table_args__ = {'comment': '供应商到货确认主表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    arrival_confirm_no = Column(String(50), nullable=False, unique=True, comment='Arrival confirm no')
    delivery_id = Column(BigInteger, nullable=False, comment='Supplier delivery ID')
    delivery_no = Column(String(50), nullable=True, comment='Supplier delivery no')
    arrival_status = Column(String(30), nullable=True, default='pending_arrival_confirm', comment='Arrival status')
    confirmed_by = Column(BigInteger, nullable=True, comment='Confirmed by')
    confirmed_at = Column(DateTime, nullable=True, comment='Confirmed at')
    remark = Column(String(500), nullable=True, comment='Remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='Updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='Soft delete flag')


class PurchaseSupplierArrivalConfirmDetail(Base):
    __tablename__ = 'purchase_supplier_arrival_confirm_detail'
    __table_args__ = {'comment': '供应商到货确认明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    arrival_confirm_id = Column(BigInteger, nullable=False, comment='Arrival confirm ID')
    delivery_detail_id = Column(BigInteger, nullable=False, comment='Delivery detail ID')
    shipped_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='Shipped quantity')
    confirmed_arrival_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='Confirmed arrival quantity')
    missing_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='Missing quantity')
    damaged_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='Damaged quantity')
    exception_flag = Column(SmallInteger, nullable=True, default=0, comment='Exception flag')
    remark = Column(String(500), nullable=True, comment='Remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
