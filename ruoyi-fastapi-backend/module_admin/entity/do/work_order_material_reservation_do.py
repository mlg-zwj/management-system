from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class WorkOrderMaterialReservation(Base):
    """工单物料预占明细。"""

    __tablename__ = 'work_order_material_reservation'
    __table_args__ = {'comment': '工单物料预占明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    work_order_id = Column(BigInteger, nullable=False, comment='工单ID')
    order_no = Column(String(50), nullable=True, comment='工单编号')
    project_no = Column(String(50), nullable=True, comment='项目号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    inbound_allocation_id = Column(BigInteger, nullable=True, comment='归属/分配记录ID')
    allocation_source_type = Column(String(50), nullable=True, comment='归属/分配来源类型')
    ownership_mode_snapshot = Column(String(50), nullable=True, comment='归属方式快照')
    target_requirement_type = Column(String(50), nullable=True, comment='目标需求类型')
    target_requirement_id = Column(BigInteger, nullable=True, comment='目标需求ID')
    material_requirement_id = Column(BigInteger, nullable=True, comment='钢料需求ID')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    batch_no = Column(String(50), nullable=True, comment='批次号')
    material_id = Column(BigInteger, nullable=False, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    reserved_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='预占数量')
    released_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='已释放数量')
    reservation_status = Column(SmallInteger, nullable=False, default=0, comment='预占状态：0-预占中，1-已释放')
    release_reason = Column(Text, nullable=True, comment='释放原因')
    released_at = Column(DateTime, nullable=True, comment='释放时间')
    released_by = Column(BigInteger, nullable=True, comment='释放人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
