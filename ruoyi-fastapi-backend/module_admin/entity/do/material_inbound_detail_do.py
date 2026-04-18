from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class MaterialInboundDetail(Base):
    """
    物料入库明细表
    """
    __tablename__ = 'material_inbound_detail'
    __table_args__ = {'comment': '物料入库明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    inbound_id = Column(BigInteger, nullable=False, comment='入库单ID')
    inbound_no = Column(String(50), nullable=True, comment='入库单号')
    order_id = Column(BigInteger, nullable=True, comment='采购订单ID')
    order_no = Column(String(50), nullable=True, comment='采购订单号')
    order_detail_id = Column(BigInteger, nullable=True, comment='采购订单明细ID')
    supplier_delivery_id = Column(BigInteger, nullable=True, comment='供应商发货单ID')
    supplier_delivery_detail_id = Column(BigInteger, nullable=True, comment='供应商发货明细ID')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    order_quantity = Column(Numeric(10, 3), nullable=True, comment='订单数量')
    inbound_quantity = Column(Numeric(10, 3), nullable=True, comment='入库数量')
    qualified_quantity = Column(Numeric(10, 3), nullable=True, comment='合格数量')
    unqualified_quantity = Column(Numeric(10, 3), nullable=True, comment='不合格数量')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    total_price = Column(Numeric(12, 2), nullable=True, comment='总价')
    batch_no = Column(String(50), nullable=True, comment='批次号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    production_date = Column(DateTime, nullable=True, comment='生产日期')
    expiry_date = Column(DateTime, nullable=True, comment='有效期')
    inspect_result = Column(SmallInteger, nullable=True, comment='检验结果：0-待检，1-合格，2-不合格')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
