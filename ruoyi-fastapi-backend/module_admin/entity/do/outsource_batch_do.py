from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class OutsourceBatch(Base):
    """
    委外批次表
    """
    __tablename__ = 'outsource_batch'
    __table_args__ = {'comment': '委外批次表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    batch_no = Column(String(50), nullable=False, unique=True, comment='批次号')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    outsource_scope = Column(String(20), nullable=False, comment='委外范围：part-零件委外 operation-工序委外')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商ID')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-草稿 1-已导出 2-已发外 3-已完成 4-已作废')
    item_count = Column(BigInteger, nullable=True, default=0, comment='明细数量')
    total_quantity = Column(Numeric(14, 3), nullable=True, default=0, comment='批次数量合计')
    total_amount = Column(Numeric(14, 2), nullable=True, default=0, comment='批次金额合计')
    export_count = Column(BigInteger, nullable=True, default=0, comment='导出次数')
    last_export_time = Column(DateTime, nullable=True, comment='最后导出时间')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')


class OutsourceBatchItem(Base):
    """
    委外批次明细表
    """
    __tablename__ = 'outsource_batch_item'
    __table_args__ = {'comment': '委外批次明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    batch_id = Column(BigInteger, nullable=False, comment='批次ID')
    batch_no = Column(String(50), nullable=True, comment='批次号快照')
    outsource_order_id = Column(BigInteger, nullable=False, comment='委外工单ID')
    order_no = Column(String(50), nullable=True, comment='委外单号快照')
    source_no = Column(String(100), nullable=True, comment='源单快照')
    project_id = Column(BigInteger, nullable=True, comment='项目ID快照')
    project_no = Column(String(50), nullable=True, comment='项目编号快照')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID快照')
    mold_no = Column(String(50), nullable=True, comment='模具号快照')
    part_id = Column(BigInteger, nullable=True, comment='零件ID快照')
    part_no = Column(String(50), nullable=True, comment='零件编号快照')
    part_name = Column(String(200), nullable=True, comment='零件名称快照')
    material = Column(String(100), nullable=True, comment='材质快照')
    length = Column(Numeric(14, 2), nullable=True, comment='长快照')
    width = Column(Numeric(14, 2), nullable=True, comment='宽快照')
    height = Column(Numeric(14, 2), nullable=True, comment='高快照')
    theoretical_weight = Column(Numeric(14, 3), nullable=True, comment='理论重量快照')
    heat_treatment = Column(String(100), nullable=True, comment='热处理快照')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID快照')
    process_name = Column(String(200), nullable=True, comment='工艺名称快照')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID快照')
    operation_name = Column(String(200), nullable=True, comment='工序名称快照')
    outsource_scope = Column(String(20), nullable=False, comment='委外范围快照')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商ID快照')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称快照')
    quantity = Column(Numeric(10, 2), nullable=True, comment='数量快照')
    unit_price = Column(Numeric(14, 2), nullable=True, comment='单价快照')
    accounting_unit_price = Column(Numeric(14, 2), nullable=True, comment='核算单价快照')
    accounting_heat_treatment_fee = Column(Numeric(14, 2), nullable=True, comment='核算热处理费快照')
    accounting_process = Column(String(200), nullable=True, comment='核算加工工艺快照')
    accounting_processing_fee = Column(Numeric(14, 2), nullable=True, comment='核算加工费快照')
    total_amount = Column(Numeric(14, 2), nullable=True, comment='金额快照')
    request_line_remark = Column(Text, nullable=True, comment='请购行备注快照')
    required_ship_date = Column(Date, nullable=True, comment='需求发货日期快照')
    required_receive_date = Column(Date, nullable=True, comment='需求收货日期快照')
    sort_no = Column(BigInteger, nullable=True, default=0, comment='排序号')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
