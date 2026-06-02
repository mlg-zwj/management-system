from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PartInventoryFlow(Base):
    """Append-only part inventory movement flow."""

    __tablename__ = 'part_inventory_flow'
    __table_args__ = {'comment': 'part inventory movement flow'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    flow_no = Column(String(100), nullable=False, unique=True)
    flow_type = Column(String(30), nullable=False)
    business_type = Column(String(50), nullable=False)
    source_event_key = Column(String(200), nullable=True, unique=True)
    callback_ref = Column(String(150), nullable=True)
    inventory_type = Column(String(30), nullable=True)
    inventory_id = Column(BigInteger, nullable=True)
    inventory_no = Column(String(100), nullable=True)
    source_inventory_type = Column(String(30), nullable=True)
    source_inventory_id = Column(BigInteger, nullable=True)
    source_inventory_no = Column(String(100), nullable=True)
    target_inventory_type = Column(String(30), nullable=True)
    target_inventory_id = Column(BigInteger, nullable=True)
    target_inventory_no = Column(String(100), nullable=True)
    source_warehouse_id = Column(BigInteger, nullable=True)
    source_warehouse_no = Column(String(50), nullable=True)
    source_warehouse_name = Column(String(100), nullable=True)
    target_warehouse_id = Column(BigInteger, nullable=True)
    target_warehouse_no = Column(String(50), nullable=True)
    target_warehouse_name = Column(String(100), nullable=True)
    mold_id = Column(BigInteger, nullable=True)
    mold_no = Column(String(100), nullable=True)
    part_id = Column(BigInteger, nullable=True)
    part_no = Column(String(100), nullable=True)
    part_name = Column(String(200), nullable=True)
    quantity = Column(Numeric(18, 3), nullable=False, default=0)
    before_quantity = Column(Numeric(18, 3), nullable=True)
    after_quantity = Column(Numeric(18, 3), nullable=True)
    source_system = Column(String(50), nullable=True)
    source_order_id = Column(BigInteger, nullable=True)
    source_order_no = Column(String(100), nullable=True)
    source_operation_id = Column(String(50), nullable=True)
    source_operation_name = Column(String(200), nullable=True)
    target_operation_id = Column(String(50), nullable=True)
    target_operation_name = Column(String(200), nullable=True)
    operation_snapshot_json = Column(JSONB, nullable=True)
    callback_path = Column(String(300), nullable=True)
    callback_payload_json = Column(JSONB, nullable=True)
    callback_status = Column(String(30), nullable=True)
    callback_error = Column(Text, nullable=True)
    callback_attempts = Column(BigInteger, nullable=False, default=0)
    last_callback_at = Column(DateTime, nullable=True)
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
