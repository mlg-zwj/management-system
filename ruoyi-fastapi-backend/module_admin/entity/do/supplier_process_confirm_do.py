from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String

from config.database import Base


class SupplierProcessConfirm(Base):
    """Supplier processing-state confirmation before cancel/return operations."""

    __tablename__ = 'supplier_process_confirm'
    __table_args__ = {'comment': '供应商加工状态确认表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    confirm_no = Column(String(64), nullable=False, unique=True, comment='确认单号')
    source_type = Column(String(32), nullable=False, comment='来源类型：purchase_order/outsourcing_order')
    source_id = Column(BigInteger, nullable=False, comment='来源单据 ID')
    source_no = Column(String(64), nullable=True, comment='来源单据编号')
    operation_type = Column(String(32), nullable=False, comment='操作类型：cancel/return/change_supplier')
    supplier_id = Column(BigInteger, nullable=False, comment='供应商 ID')
    supplier_name = Column(String(128), nullable=True, comment='供应商名称快照')
    confirm_status = Column(String(32), nullable=False, default='pending', comment='确认状态：pending/confirmed')
    processed_result = Column(String(32), nullable=True, comment='加工结果：processed/not_processed')
    request_reason = Column(String(500), nullable=True, comment='发起原因')
    supplier_remark = Column(String(500), nullable=True, comment='供应商备注')
    request_by = Column(BigInteger, nullable=True, comment='发起人')
    request_by_name = Column(String(100), nullable=True, comment='发起人名称')
    request_time = Column(DateTime, nullable=True, default=datetime.now, comment='发起时间')
    confirm_by = Column(BigInteger, nullable=True, comment='确认人')
    confirm_by_name = Column(String(100), nullable=True, comment='确认人名称')
    confirm_time = Column(DateTime, nullable=True, comment='供应商确认时间')
    create_time = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    update_time = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
