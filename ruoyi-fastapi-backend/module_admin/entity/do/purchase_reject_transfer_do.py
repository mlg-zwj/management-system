from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseRejectTransferTask(Base):
    __tablename__ = 'purchase_reject_transfer_task'
    __table_args__ = {'comment': 'Supplier reject transfer task'}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_group_id = Column(BigInteger, nullable=True)
    source_group_no = Column(String(100), nullable=True)
    source_order_id = Column(BigInteger, nullable=False)
    source_order_no = Column(String(100), nullable=True)
    request_id = Column(BigInteger, nullable=True)
    request_no = Column(String(100), nullable=True)
    rejected_supplier_id = Column(BigInteger, nullable=True)
    rejected_supplier_name = Column(String(200), nullable=True)
    reject_reason = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, default='pending_transfer')
    recommended_supplier_id = Column(BigInteger, nullable=True)
    recommended_supplier_name = Column(String(200), nullable=True)
    target_group_id = Column(BigInteger, nullable=True)
    target_group_no = Column(String(100), nullable=True)
    target_order_id = Column(BigInteger, nullable=True)
    target_order_no = Column(String(100), nullable=True)
    handled_by = Column(BigInteger, nullable=True)
    handled_by_name = Column(String(100), nullable=True)
    handled_at = Column(DateTime, nullable=True)
    remark = Column(String(500), nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_by = Column(BigInteger, nullable=True)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class PurchaseRejectTransferTaskDetail(Base):
    __tablename__ = 'purchase_reject_transfer_task_detail'
    __table_args__ = {'comment': 'Supplier reject transfer task detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    task_id = Column(BigInteger, nullable=False)
    source_order_detail_id = Column(BigInteger, nullable=False)
    request_detail_id = Column(BigInteger, nullable=True)
    source_group_detail_id = Column(BigInteger, nullable=True)
    material_no = Column(String(100), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(500), nullable=True)
    part_name = Column(String(200), nullable=True)
    transfer_quantity = Column(Numeric(18, 3), nullable=True, default=0)
    unit_price = Column(Numeric(18, 4), nullable=True)
    total_price = Column(Numeric(18, 2), nullable=True)
    target_group_detail_id = Column(BigInteger, nullable=True)
    target_order_detail_id = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
