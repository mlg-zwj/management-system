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
    processor_delivery_id = Column(BigInteger, nullable=True, comment='加工商发货单ID')
    processor_delivery_detail_id = Column(BigInteger, nullable=True, comment='加工商发货明细ID')
    outsource_order_id = Column(BigInteger, nullable=True, comment='委外工单ID')
    outsource_scope = Column(String(20), nullable=True, comment='委外范围：part-零件委外 operation-工序委外')
    is_last_operation = Column(SmallInteger, nullable=True, comment='Whether last operation: 0-no 1-yes')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    material_requirement_id = Column(BigInteger, nullable=True, comment='钢料需求ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    material_category = Column(String(50), nullable=True, comment='物料分类')
    ownership_mode_snapshot = Column(String(50), nullable=True, comment='归属方式快照')
    scope_type = Column(String(30), nullable=True, comment='需求类型')
    shared_group_code = Column(String(50), nullable=True, comment='共料组编码')
    board_part_code = Column(String(100), nullable=True, comment='板件零件编号')
    board_part_name = Column(String(200), nullable=True, comment='板件零件名称')
    inventory_identity_key = Column(String(300), nullable=True, comment='库存识别键')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    length = Column(Numeric(10, 3), nullable=True, comment='长度(mm)')
    width = Column(Numeric(10, 3), nullable=True, comment='宽度(mm)')
    height = Column(Numeric(10, 3), nullable=True, comment='高度(mm)')
    weight = Column(Numeric(10, 3), nullable=True, comment='重量(KG)')
    order_quantity = Column(Numeric(10, 3), nullable=True, comment='订单数量')
    inbound_quantity = Column(Numeric(10, 3), nullable=True, comment='入库数量')
    qualified_quantity = Column(Numeric(10, 3), nullable=True, comment='合格数量')
    unqualified_quantity = Column(Numeric(10, 3), nullable=True, comment='不合格数量')
    assigned_quantity = Column(Numeric(10, 3), nullable=True, comment='已归属/已分配数量')
    unassigned_quantity = Column(Numeric(10, 3), nullable=True, comment='未分配数量')
    assignment_status = Column(String(50), nullable=True, comment='归属/分配状态')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    total_price = Column(Numeric(12, 2), nullable=True, comment='总价')
    batch_no = Column(String(50), nullable=True, comment='批次号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID')
    operation_name = Column(String(200), nullable=True, comment='工序名称')
    production_date = Column(DateTime, nullable=True, comment='生产日期')
    expiry_date = Column(DateTime, nullable=True, comment='有效期')
    inspect_result = Column(SmallInteger, nullable=True, comment='检验结果：0-待检，1-合格，2-不合格')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
