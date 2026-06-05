from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PartInventoryOutbound(Base):
    """Semi-finished outbound order."""

    __tablename__ = 'part_inventory_outbound'
    __table_args__ = {'comment': 'semi-finished outbound order'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    outbound_no = Column(String(100), nullable=False, unique=True)
    outbound_type = Column(String(30), nullable=False, default='outsource')
    status = Column(String(30), nullable=False, default='draft')
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    outbound_time = Column(DateTime, nullable=True)
    callback_status = Column(String(30), nullable=True)
    callback_error = Column(Text, nullable=True)
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    confirmed_by = Column(BigInteger, nullable=True)
    confirmed_at = Column(DateTime, nullable=True)


class PartInventoryOutboundItem(Base):
    """Semi-finished outbound order item."""

    __tablename__ = 'part_inventory_outbound_item'
    __table_args__ = {'comment': 'semi-finished outbound order item'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    outbound_id = Column(BigInteger, ForeignKey('part_inventory_outbound.id'), nullable=False)
    inventory_id = Column(BigInteger, nullable=False)
    inventory_no = Column(String(100), nullable=True)
    mold_no = Column(String(100), nullable=True)
    part_no = Column(String(100), nullable=True)
    part_name = Column(String(200), nullable=True)
    quantity = Column(Numeric(18, 3), nullable=False, default=0)
    callback_ref = Column(String(150), nullable=True)
    source_order_no = Column(String(100), nullable=True)
    operation_snapshot_json = Column(JSONB, nullable=True)
