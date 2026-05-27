from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PartInventory(Base):
    """Part finished/semi-finished inventory."""

    __tablename__ = 'part_inventory'
    __table_args__ = {'comment': '零件库存表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    inventory_no = Column(String(50), nullable=False, unique=True, comment='库存编号')
    inventory_type = Column(String(30), nullable=False, comment='库存类别：semi_finished-半成品，finished-成品')
    warehouse_id = Column(BigInteger, nullable=False, comment='仓库ID')
    warehouse_no = Column(String(50), nullable=False, comment='仓库编号快照')
    warehouse_name = Column(String(100), nullable=False, comment='仓库名称快照')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(200), nullable=True, comment='零件名称')
    quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='当前库存数量')
    unit = Column(String(20), nullable=True, comment='单位')
    completed_operation_text = Column(String(500), nullable=True, comment='已完成工序')
    completed_operation_json = Column(JSONB, nullable=True, comment='已完成工序结构化快照')
    stage_remark = Column(Text, nullable=True, comment='阶段说明')
    delivery_no = Column(String(100), nullable=True, comment='发货单号')
    source_type = Column(String(30), nullable=True, comment='库存来源：outsource-委外入库，production-自制入库，manual-手工调整')
    source_no = Column(String(100), nullable=True, comment='来源单号')
    status = Column(String(30), nullable=False, default='pending_quality', comment='质检状态：pending_quality-待质检，qualified-合格，unqualified-不合格')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
