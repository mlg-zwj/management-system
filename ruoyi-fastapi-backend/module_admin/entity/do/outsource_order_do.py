from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class OutsourceOrder(Base):
    """
    委外采购/委外工单表
    """
    __tablename__ = 'outsource_order'
    __table_args__ = {'comment': '委外采购/委外工单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    order_no = Column(String(50), nullable=False, unique=True, comment='委外单号')
    source_no = Column(String(100), nullable=True, comment='源单')
    work_order_id = Column(BigInteger, nullable=True, comment='关联工单ID')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(200), nullable=True, comment='零件名称')
    material = Column(String(100), nullable=True, comment='材质')
    length = Column(Numeric(14, 2), nullable=True, comment='长')
    width = Column(Numeric(14, 2), nullable=True, comment='宽')
    height = Column(Numeric(14, 2), nullable=True, comment='高')
    theoretical_weight = Column(Numeric(14, 3), nullable=True, comment='理论重量（kg）')
    heat_treatment = Column(String(100), nullable=True, comment='热处理')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID')
    operation_name = Column(String(200), nullable=True, comment='工序名称')
    outsource_scope = Column(String(20), nullable=True, default='part', comment='委外范围：part-零件委外 operation-工序委外')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商ID')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称')
    quantity = Column(Numeric(10, 2), nullable=True, default=1, comment='数量')
    unit_price = Column(Numeric(14, 2), nullable=True, comment='单价')
    accounting_unit_price = Column(Numeric(14, 2), nullable=True, comment='核算单价')
    accounting_heat_treatment_fee = Column(Numeric(14, 2), nullable=True, comment='核算热处理费')
    accounting_process = Column(String(200), nullable=True, comment='核算加工工艺')
    accounting_processing_fee = Column(Numeric(14, 2), nullable=True, comment='核算加工费')
    total_amount = Column(Numeric(14, 2), nullable=True, comment='总计费用')
    currency = Column(String(10), nullable=True, default='CNY', comment='币种')
    plan_delivery_date = Column(DateTime, nullable=True, comment='计划交付日期')
    actual_delivery_date = Column(DateTime, nullable=True, comment='实际交付日期')
    request_line_remark = Column(Text, nullable=True, comment='请购行备注')
    required_ship_date = Column(Date, nullable=True, comment='需求发货日期')
    required_receive_date = Column(Date, nullable=True, comment='需求收货日期')
    outsource_start_time = Column(DateTime, nullable=True, comment='委外开始时间')
    outsource_end_time = Column(DateTime, nullable=True, comment='委外结束时间')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待发单 1-已发单 2-生产中 3-已完成 4-已取消')
    priority = Column(SmallInteger, nullable=True, default=0, comment='优先级：0-普通 1-加急 2-特急')
    quality_status = Column(SmallInteger, nullable=True, default=0, comment='质检状态：0-待检 1-合格 2-不合格')
    contact_person = Column(String(50), nullable=True, comment='联系人')
    contact_phone = Column(String(20), nullable=True, comment='联系电话')
    delivery_address = Column(String(500), nullable=True, comment='送货地址')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')


class OutsourceTracking(Base):
    """
    委外跟踪记录表
    """
    __tablename__ = 'outsource_tracking'
    __table_args__ = {'comment': '委外跟踪记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    outsource_order_id = Column(BigInteger, nullable=False, comment='委外工单ID')
    tracking_type = Column(SmallInteger, nullable=True, default=1, comment='跟踪类型：1-进度更新 2-质检记录 3-交付记录 4-其他')
    tracking_content = Column(Text, nullable=True, comment='跟踪内容')
    progress_percent = Column(SmallInteger, nullable=True, comment='进度百分比')
    quantity_completed = Column(Numeric(10, 2), nullable=True, comment='已完成数量')
    quantity_qualified = Column(Numeric(10, 2), nullable=True, comment='合格数量')
    tracking_time = Column(DateTime, nullable=True, default=datetime.now, comment='跟踪时间')
    tracker_id = Column(BigInteger, nullable=True, comment='跟踪人ID')
    tracker_name = Column(String(50), nullable=True, comment='跟踪人姓名')
    attachment_url = Column(String(500), nullable=True, comment='附件地址')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
