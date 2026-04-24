from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class InboundAllocation(Base):
    __tablename__ = 'inbound_allocation'
    __table_args__ = {'comment': '入库分配表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    inbound_id = Column(BigInteger, nullable=False, comment='入库单ID')
    inbound_no = Column(String(50), nullable=True, comment='入库单号')
    inbound_detail_id = Column(BigInteger, nullable=True, comment='入库明细ID')
    source_type = Column(String(50), nullable=True, comment='来源类型')
    ownership_mode_snapshot = Column(String(50), nullable=True, comment='归属方式快照')
    target_requirement_type = Column(String(50), nullable=True, comment='目标需求类型')
    target_requirement_id = Column(BigInteger, nullable=True, comment='目标需求ID')
    material_requirement_id = Column(BigInteger, nullable=True, comment='钢料需求ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    allocated_quantity = Column(Numeric(10, 3), nullable=True, comment='分配数量')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    bom_no = Column(String(50), nullable=True, comment='BOM编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    batch_no = Column(String(50), nullable=True, comment='批次号')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-已分配，1-已领料，2-已消耗')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
