from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseRequestDetail(Base):
    """
    采购申请明细表
    """

    __tablename__ = 'purchase_request_detail'
    __table_args__ = {'comment': '采购申请明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    request_id = Column(BigInteger, nullable=False, comment='采购申请单ID')
    request_no = Column(String(50), nullable=True, comment='采购申请单号')
    material_requirement_id = Column(BigInteger, nullable=True, comment='板料需求ID')
    scope_type = Column(String(30), nullable=True, comment='需求范围：part/shared_group/mold_common')
    shared_group_code = Column(String(50), nullable=True, comment='共料组编码')
    board_part_code = Column(String(100), nullable=True, comment='拼料板零件编号')
    board_part_name = Column(String(200), nullable=True, comment='拼料板零件名称')
    length = Column(Numeric(10, 3), nullable=True, comment='长度(mm)')
    width = Column(Numeric(10, 3), nullable=True, comment='宽度(mm)')
    height = Column(Numeric(10, 3), nullable=True, comment='高度(mm)')
    weight = Column(Numeric(10, 3), nullable=True, comment='重量(KG)')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    quantity = Column(Numeric(10, 3), nullable=True, comment='申请数量')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    total_price = Column(Numeric(12, 2), nullable=True, comment='总价')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商ID')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    ordered_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='已下单数量')
    inbound_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='已到货数量')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待处理 1-已审批未下单 2-已下单 3-部分到货 4-已完成')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='设计变更影响标记')
    design_change_impact_note = Column(String(500), nullable=True, comment='设计变更影响说明')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
