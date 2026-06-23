from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseSupplierDelivery(Base):
    """Supplier shipment to company warehouse."""

    __tablename__ = 'purchase_supplier_delivery'
    __table_args__ = {'comment': 'purchase supplier delivery'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    delivery_no = Column(String(50), nullable=False, unique=True, comment='delivery no')
    purchase_order_id = Column(BigInteger, nullable=False, comment='purchase order id')
    purchase_order_no = Column(String(50), nullable=True, comment='purchase order no')
    partner_id = Column(BigInteger, nullable=False, comment='supplier partner id')
    partner_name = Column(String(200), nullable=True, comment='supplier partner name')
    delivery_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='delivery quantity')
    arrival_confirmed_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival confirmed quantity')
    arrival_exception_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival exception quantity')
    received_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='received quantity')
    return_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='returned quantity')
    logistics_no = Column(String(100), nullable=True, comment='logistics no')
    delivery_time = Column(DateTime, nullable=True, comment='delivery time')
    expected_arrival_time = Column(DateTime, nullable=True, comment='expected arrival time')
    qr_token = Column(String(100), nullable=True, unique=True, comment='delivery qr token')
    qr_version = Column(SmallInteger, nullable=True, default=1, comment='delivery qr version')
    qr_code_url = Column(String(500), nullable=True, comment='delivery qr scan url')
    qr_generated_at = Column(DateTime, nullable=True, comment='delivery qr generated at')
    receive_mode = Column(String(30), nullable=True, comment='receive mode snapshot')
    receive_site_id = Column(BigInteger, nullable=True, comment='receive site id snapshot')
    receive_site_name = Column(String(200), nullable=True, comment='receive site name snapshot')
    receive_site_type = Column(String(50), nullable=True, comment='receive site type snapshot')
    receiver_partner_id = Column(BigInteger, nullable=True, comment='receiver partner id snapshot')
    receiver_partner_name = Column(String(200), nullable=True, comment='receiver partner name snapshot')
    receiver_address = Column(String(500), nullable=True, comment='receiver address snapshot')
    source_direct_delivery_id = Column(BigInteger, nullable=True, comment='source direct delivery id')
    status = Column(String(30), nullable=True, default='shipping', comment='shipping/partial_received/received/cancelled')
    arrival_status = Column(String(30), nullable=True, default='pending_arrival_confirm', comment='pending_arrival_confirm/partial_arrival_confirmed/arrival_confirmed/cancelled')
    modify_confirm_status = Column(String(30), nullable=True, default='none', comment='none/pending/confirmed/rejected')
    pending_modify_request_id = Column(BigInteger, nullable=True, comment='pending supplier delivery modify request id')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='soft delete flag')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')


class PurchaseSupplierDeliveryDetail(Base):
    """Supplier shipment detail."""

    __tablename__ = 'purchase_supplier_delivery_detail'
    __table_args__ = {'comment': 'purchase supplier delivery detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    delivery_id = Column(BigInteger, nullable=False, comment='delivery id')
    delivery_no = Column(String(50), nullable=True, comment='delivery no')
    purchase_order_id = Column(BigInteger, nullable=False, comment='purchase order id')
    purchase_order_no = Column(String(50), nullable=True, comment='purchase order no')
    purchase_order_detail_id = Column(BigInteger, nullable=False, comment='purchase order detail id')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    unit = Column(String(20), nullable=True, comment='unit')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    part_no = Column(String(50), nullable=True, comment='part no')
    delivery_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='delivery quantity')
    receive_mode = Column(String(30), nullable=True, comment='receive mode snapshot')
    receive_site_id = Column(BigInteger, nullable=True, comment='receive site id snapshot')
    source_direct_delivery_id = Column(BigInteger, nullable=True, comment='source direct delivery id')
    arrival_confirmed_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival confirmed quantity')
    arrival_exception_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival exception quantity')
    received_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='received quantity')
    return_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='returned quantity')
    remark = Column(String(500), nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')


class PurchaseSupplierDeliveryException(Base):
    """Supplier delivery exception / returned quantity record."""

    __tablename__ = 'purchase_supplier_delivery_exception'
    __table_args__ = {'comment': 'purchase supplier delivery exception'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    delivery_id = Column(BigInteger, nullable=False, comment='delivery id')
    delivery_detail_id = Column(BigInteger, nullable=False, comment='delivery detail id')
    purchase_order_id = Column(BigInteger, nullable=True, comment='purchase order id')
    purchase_order_no = Column(String(50), nullable=True, comment='purchase order no')
    purchase_order_detail_id = Column(BigInteger, nullable=True, comment='purchase order detail id')
    partner_id = Column(BigInteger, nullable=True, comment='supplier partner id')
    partner_name = Column(String(200), nullable=True, comment='supplier partner name')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    exception_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='exception quantity')
    exception_type = Column(String(50), nullable=True, comment='exception type')
    remark = Column(String(500), nullable=True, comment='exception remark')
    process_status = Column(String(30), nullable=True, default='created', comment='created/processing/closed')
    process_remark = Column(String(500), nullable=True, comment='process remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')


class PurchaseSupplierDeliveryChangeLog(Base):
    """Supplier delivery edit audit log."""

    __tablename__ = 'purchase_supplier_delivery_change_log'
    __table_args__ = {'comment': 'purchase supplier delivery change log'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    delivery_id = Column(BigInteger, nullable=False, comment='delivery id')
    delivery_no = Column(String(50), nullable=True, comment='delivery no')
    change_type = Column(String(30), nullable=True, comment='edit_header/edit_detail/edit_full')
    before_payload = Column(Text, nullable=True, comment='before payload json')
    after_payload = Column(Text, nullable=True, comment='after payload json')
    change_reason = Column(String(500), nullable=True, comment='change reason')
    changed_by = Column(BigInteger, nullable=True, comment='changed by')
    changed_by_name = Column(String(100), nullable=True, comment='changed by name')
    changed_at = Column(DateTime, nullable=True, default=datetime.now, comment='changed at')


class PurchaseSupplierDeliveryModifyRequest(Base):
    """Supplier delivery modify request waiting for supplier confirmation."""

    __tablename__ = 'purchase_supplier_delivery_modify_request'
    __table_args__ = {'comment': 'purchase supplier delivery modify request'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    request_no = Column(String(50), nullable=False, unique=True, comment='request no')
    delivery_id = Column(BigInteger, nullable=False, comment='delivery id')
    delivery_no = Column(String(50), nullable=True, comment='delivery no')
    partner_id = Column(BigInteger, nullable=True, comment='supplier partner id')
    partner_name = Column(String(200), nullable=True, comment='supplier partner name')
    before_payload = Column(Text, nullable=True, comment='before payload json')
    after_payload = Column(Text, nullable=True, comment='after payload json')
    change_reason = Column(String(500), nullable=True, comment='change reason')
    status = Column(String(30), nullable=True, default='pending', comment='pending/confirmed/rejected/closed')
    supplier_remark = Column(String(500), nullable=True, comment='supplier remark')
    exception_id = Column(BigInteger, nullable=True, comment='related delivery exception id')
    requested_by = Column(BigInteger, nullable=True, comment='requested by')
    requested_by_name = Column(String(100), nullable=True, comment='requested by name')
    requested_at = Column(DateTime, nullable=True, default=datetime.now, comment='requested at')
    confirmed_by = Column(BigInteger, nullable=True, comment='confirmed by')
    confirmed_by_name = Column(String(100), nullable=True, comment='confirmed by name')
    confirmed_at = Column(DateTime, nullable=True, comment='confirmed at')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='soft delete flag')
