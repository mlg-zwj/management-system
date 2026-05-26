from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseDeliveryPlan(Base):
    """Purchase order detail delivery execution split."""

    __tablename__ = 'purchase_delivery_plan'
    __table_args__ = {'comment': 'purchase delivery execution split plan'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    plan_no = Column(String(50), nullable=False, unique=True)
    purchase_order_id = Column(BigInteger, nullable=False)
    purchase_order_no = Column(String(50), nullable=True)
    purchase_order_detail_id = Column(BigInteger, nullable=False)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    material_id = Column(BigInteger, nullable=True)
    material_no = Column(String(50), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(200), nullable=True)
    unit = Column(String(20), nullable=True)
    mold_id = Column(BigInteger, nullable=True)
    mold_no = Column(String(50), nullable=True)
    part_id = Column(BigInteger, nullable=True)
    part_no = Column(String(50), nullable=True)
    part_name = Column(String(200), nullable=True)
    planned_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    shipped_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    received_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    confirmed_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    receive_mode = Column(String(30), nullable=False, default='company_warehouse')
    receive_site_id = Column(BigInteger, nullable=True)
    receive_site_name = Column(String(200), nullable=True)
    receive_site_type = Column(String(30), nullable=True)
    receiver_partner_id = Column(BigInteger, nullable=True)
    receiver_partner_name = Column(String(200), nullable=True)
    address_snapshot = Column(String(500), nullable=True)
    contact_snapshot = Column(String(100), nullable=True)
    phone_snapshot = Column(String(50), nullable=True)
    status = Column(String(40), nullable=False, default='pending_ship')
    source_plan_id = Column(BigInteger, nullable=True)
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_by = Column(BigInteger, nullable=True)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class OutsourceDeliveryReceipt(Base):
    """Processor receipt for direct-to-outsource delivery."""

    __tablename__ = 'outsource_delivery_receipt'
    __table_args__ = {'comment': 'outsource direct delivery receipt'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    receipt_no = Column(String(50), nullable=False, unique=True)
    delivery_plan_id = Column(BigInteger, nullable=False)
    purchase_order_id = Column(BigInteger, nullable=False)
    purchase_order_detail_id = Column(BigInteger, nullable=False)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    processor_id = Column(BigInteger, nullable=False)
    processor_name = Column(String(200), nullable=True)
    received_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    exception_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    receipt_status = Column(String(40), nullable=True, default='processor_received')
    receipt_voucher = Column(String(500), nullable=True)
    exception_remark = Column(String(500), nullable=True)
    received_by = Column(BigInteger, nullable=True)
    received_by_name = Column(String(100), nullable=True)
    received_time = Column(DateTime, nullable=True)
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class OutsourceDeliveryCompanyConfirm(Base):
    """Company review for direct-to-outsource receipt."""

    __tablename__ = 'outsource_delivery_company_confirm'
    __table_args__ = {'comment': 'company confirmation for outsource direct delivery'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    confirm_no = Column(String(50), nullable=False, unique=True)
    delivery_plan_id = Column(BigInteger, nullable=False)
    receipt_id = Column(BigInteger, nullable=False)
    confirmed_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    purchase_in_price = Column(Numeric(14, 4), nullable=True, default=0)
    purchase_in_amount = Column(Numeric(14, 2), nullable=True, default=0)
    outsource_out_price = Column(Numeric(14, 4), nullable=True, default=0)
    outsource_out_amount = Column(Numeric(14, 2), nullable=True, default=0)
    price_diff_amount = Column(Numeric(14, 2), nullable=True, default=0)
    price_diff_reason = Column(String(500), nullable=True)
    confirm_status = Column(String(40), nullable=True, default='company_confirmed')
    virtual_inbound_flow_id = Column(BigInteger, nullable=True)
    virtual_outbound_flow_id = Column(BigInteger, nullable=True)
    confirmed_by = Column(BigInteger, nullable=True)
    confirmed_by_name = Column(String(100), nullable=True)
    confirmed_time = Column(DateTime, nullable=True)
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class PurchaseVirtualStockFlow(Base):
    """Virtual inbound/outbound cost flow for direct-to-outsource purchases."""

    __tablename__ = 'purchase_virtual_stock_flow'
    __table_args__ = {'comment': 'virtual inbound and outbound stock cost flow'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    flow_no = Column(String(50), nullable=False, unique=True)
    flow_type = Column(String(40), nullable=False)
    delivery_plan_id = Column(BigInteger, nullable=False)
    receipt_id = Column(BigInteger, nullable=True)
    company_confirm_id = Column(BigInteger, nullable=True)
    purchase_order_id = Column(BigInteger, nullable=True)
    purchase_order_detail_id = Column(BigInteger, nullable=True)
    outsource_order_id = Column(BigInteger, nullable=True)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    processor_id = Column(BigInteger, nullable=True)
    processor_name = Column(String(200), nullable=True)
    material_id = Column(BigInteger, nullable=True)
    material_no = Column(String(50), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(200), nullable=True)
    unit = Column(String(20), nullable=True)
    quantity = Column(Numeric(10, 3), nullable=True, default=0)
    unit_price = Column(Numeric(14, 4), nullable=True, default=0)
    amount = Column(Numeric(14, 2), nullable=True, default=0)
    source_flow_id = Column(BigInteger, nullable=True)
    status = Column(String(40), nullable=True, default='created')
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_by_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    cancelled_by = Column(BigInteger, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancel_remark = Column(String(500), nullable=True)
    is_deleted = Column(SmallInteger, nullable=True, default=0)
