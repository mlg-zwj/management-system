from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PartInventory(Base):
    """Part finished/semi-finished inventory."""

    __tablename__ = 'part_inventory'
    __table_args__ = {'comment': 'part inventory'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    inventory_no = Column(String(50), nullable=False, unique=True, comment='inventory no')
    inventory_type = Column(String(30), nullable=False, comment='semi_finished/finished')
    warehouse_id = Column(BigInteger, nullable=False, comment='warehouse id')
    warehouse_no = Column(String(50), nullable=False, comment='warehouse no snapshot')
    warehouse_name = Column(String(100), nullable=False, comment='warehouse name snapshot')
    project_no = Column(String(50), nullable=True, comment='project no')
    mold_id = Column(BigInteger, nullable=True, comment='mold id')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    mold_name = Column(String(200), nullable=True, comment='mold name')
    part_id = Column(BigInteger, nullable=True, comment='part id')
    part_no = Column(String(50), nullable=True, comment='part no')
    part_name = Column(String(200), nullable=True, comment='part name')
    quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='quantity')
    unit = Column(String(20), nullable=True, comment='unit')
    completed_operation_text = Column(String(500), nullable=True, comment='completed operation text')
    completed_operation_json = Column(JSONB, nullable=True, comment='completed operation snapshot')
    pending_operation_json = Column(JSONB, nullable=True, comment='pending operation snapshot')
    outsource_operation_json = Column(JSONB, nullable=True, comment='outsource operation snapshot')
    next_operation_id = Column(String(50), nullable=True, comment='next operation id')
    next_operation_name = Column(String(200), nullable=True, comment='next operation name')
    next_operation_mode = Column(String(30), nullable=True, comment='internal/outsource/adjustable')
    stage_remark = Column(Text, nullable=True, comment='stage remark')
    delivery_no = Column(String(100), nullable=True, comment='delivery no')
    source_type = Column(String(30), nullable=True, comment='source type')
    source_no = Column(String(100), nullable=True, comment='source no')
    status = Column(String(30), nullable=False, default='pending_quality', comment='legacy quality status')
    inventory_status = Column(String(30), nullable=False, default='locked', comment='inventory availability status')
    quality_status = Column(String(30), nullable=False, default='pending_quality', comment='quality status')
    source_system = Column(String(50), nullable=True, comment='source system')
    source_order_id = Column(BigInteger, nullable=True, comment='source order id')
    source_order_no = Column(String(100), nullable=True, comment='source order no')
    callback_ref = Column(String(150), nullable=True, comment='cross-system callback ref')
    batch_no = Column(String(100), nullable=True, comment='batch no')
    source_inventory_type = Column(String(30), nullable=True, comment='source inventory type')
    source_inventory_id = Column(BigInteger, nullable=True, comment='source inventory id')
    source_inventory_no = Column(String(100), nullable=True, comment='source inventory no')
    source_operation_id = Column(String(50), nullable=True, comment='source operation id')
    source_operation_name = Column(String(200), nullable=True, comment='source operation name')
    target_operation_id = Column(String(50), nullable=True, comment='target operation id')
    target_operation_name = Column(String(200), nullable=True, comment='target operation name')
    location_id = Column(BigInteger, nullable=True, comment='location id')
    location_no = Column(String(100), nullable=True, comment='location no')
    location_name = Column(String(200), nullable=True, comment='location name')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
