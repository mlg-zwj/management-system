from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseOrderDetail(Base):
    """
    采购订单明细表
    """

    __tablename__ = 'purchase_order_detail'
    __table_args__ = {'comment': '采购订单明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    order_id = Column(BigInteger, nullable=False, comment='采购订单ID')
    order_no = Column(String(50), nullable=True, comment='订单号')
    request_detail_id = Column(BigInteger, nullable=True, comment='采购申请明细ID')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    material_mark = Column(String(100), nullable=True, comment='材质')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    quantity = Column(Numeric(10, 3), nullable=True, comment='订购数量')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    total_price = Column(Numeric(12, 2), nullable=True, comment='总价')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    inbound_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='已入库数量')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待入库，1-部分入库，2-已完成')
    supplier_progress_percent = Column(Numeric(5, 2), nullable=True, default=0, comment='供应商完成度')
    supplier_est_finish_time = Column(DateTime, nullable=True, comment='供应商预计完成时间')
    latest_expected_date = Column(DateTime, nullable=True, comment='最新预计到货时间')
    delay_flag = Column(SmallInteger, nullable=True, default=0, comment='是否延期')
    delay_reason = Column(String(500), nullable=True, comment='延期原因')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='设计变更影响标记')
    design_change_impact_note = Column(String(500), nullable=True, comment='设计变更影响说明')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
