from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseDirectDelivery(Base):
    """Purchase material delivery sent directly to an outsource processor."""

    __tablename__ = 'purchase_direct_delivery'
    __table_args__ = {'comment': 'purchase direct delivery to outsource processor'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    delivery_no = Column(String(50), nullable=False, unique=True, comment='delivery no')
    source_type = Column(String(40), nullable=True, default='purchase_order_detail', comment='source type')
    purchase_order_id = Column(BigInteger, nullable=True, comment='purchase order id')
    purchase_order_no = Column(String(50), nullable=True, comment='purchase order no')
    purchase_order_detail_id = Column(BigInteger, nullable=True, comment='purchase order detail id')
    material_supplier_id = Column(BigInteger, nullable=True, comment='material supplier id')
    material_supplier_name = Column(String(200), nullable=True, comment='material supplier name')
    outsource_processor_id = Column(BigInteger, nullable=True, comment='outsource processor id')
    outsource_processor_name = Column(String(200), nullable=True, comment='outsource processor name')
    receive_site_id = Column(BigInteger, nullable=True, comment='receive site id')
    receive_site_name = Column(String(200), nullable=True, comment='receive site name')
    receive_site_type = Column(String(50), nullable=True, comment='receive site type')
    external_order_no = Column(String(100), nullable=True, comment='external EO order no')
    external_receiver_name = Column(String(200), nullable=True, comment='external receiver name')
    external_receiver_address = Column(String(500), nullable=True, comment='external receiver address')
    import_source = Column(String(50), nullable=True, comment='compatible import source')
    warehouse_id = Column(BigInteger, nullable=True, comment='warehouse id for material stock source')
    stock_batch_id = Column(BigInteger, nullable=True, comment='stock batch id for material stock source')
    inventory_item_id = Column(BigInteger, nullable=True, comment='inventory item id for material stock source')
    real_outbound_id = Column(BigInteger, nullable=True, comment='real outbound order id for material stock source')
    real_outbound_detail_id = Column(BigInteger, nullable=True, comment='real outbound detail id for material stock source')
    mold_id = Column(BigInteger, nullable=True, comment='mold id')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    part_id = Column(BigInteger, nullable=True, comment='part id')
    part_name = Column(String(100), nullable=True, comment='part name')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    unit = Column(String(20), nullable=True, comment='unit')
    delivery_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='delivered quantity')
    processor_confirmed_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='processor confirmed quantity')
    company_confirmed_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='company confirmed quantity')
    logistics_no = Column(String(100), nullable=True, comment='logistics no')
    supplier_delivery_time = Column(DateTime, nullable=True, comment='supplier delivery time')
    processor_confirm_time = Column(DateTime, nullable=True, comment='processor confirm time')
    company_confirm_time = Column(DateTime, nullable=True, comment='company confirm time')
    settlement_basis_flag = Column(SmallInteger, nullable=True, default=0, comment='settlement basis flag')
    exception_flag = Column(SmallInteger, nullable=True, default=0, comment='exception flag')
    exception_remark = Column(String(500), nullable=True, comment='exception remark')
    virtual_inbound_id = Column(BigInteger, nullable=True, comment='virtual inbound id')
    virtual_outbound_id = Column(BigInteger, nullable=True, comment='virtual outbound id')
    inbound_unit_price = Column(Numeric(12, 4), nullable=True, comment='virtual inbound unit price')
    outbound_unit_price = Column(Numeric(12, 4), nullable=True, comment='virtual outbound unit price')
    inbound_amount = Column(Numeric(14, 2), nullable=True, comment='virtual inbound amount')
    outbound_amount = Column(Numeric(14, 2), nullable=True, comment='virtual outbound amount')
    price_diff_amount = Column(Numeric(14, 2), nullable=True, comment='virtual stock flow price diff amount')
    status = Column(String(30), nullable=True, default='shipping', comment='shipping/processor_confirmed/company_confirmed/cancelled')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='soft delete flag')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')


class PurchaseDirectDeliveryConfirm(Base):
    """Confirmation log for purchase direct delivery."""

    __tablename__ = 'purchase_direct_delivery_confirm'
    __table_args__ = {'comment': 'purchase direct delivery confirmation log'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    direct_delivery_id = Column(BigInteger, nullable=False, comment='direct delivery id')
    confirm_type = Column(String(30), nullable=False, comment='processor_receive/company_receive')
    confirm_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='confirmed quantity')
    confirm_user_id = Column(BigInteger, nullable=True, comment='confirm user id')
    confirm_user = Column(String(100), nullable=True, comment='confirm user')
    confirm_time = Column(DateTime, nullable=True, default=datetime.now, comment='confirm time')
    exception_flag = Column(SmallInteger, nullable=True, default=0, comment='exception flag')
    exception_remark = Column(String(500), nullable=True, comment='exception remark')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
