from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class MaterialInbound(Base):
    """
    物料入库单表
    """
    __tablename__ = 'material_inbound'
    __table_args__ = {'comment': '物料入库单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    inbound_no = Column(String(50), nullable=False, unique=True, comment='入库单号')
    order_id = Column(BigInteger, nullable=True, comment='采购订单ID')
    order_no = Column(String(50), nullable=True, comment='采购订单号')
    partner_id = Column(BigInteger, nullable=True, comment='供应商ID')
    partner_name = Column(String(200), nullable=True, comment='供应商名称')
    inbound_type = Column(SmallInteger, nullable=True, default=1, comment='入库类型：1-采购入库，2-退货入库，3-其他入库')
    processor_inbound_target = Column(String(30), nullable=True, comment='加工商入库目标：finished-成品，semi_finished-半成品')
    total_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='入库总数量')
    total_amount = Column(Numeric(12, 2), nullable=True, default=0, comment='入库总金额')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待入库，1-已入库，2-已取消')
    inbound_date = Column(DateTime, nullable=True, comment='入库日期')
    warehouse = Column(String(100), nullable=True, comment='入库仓库')
    inspector_id = Column(BigInteger, nullable=True, comment='检验人ID')
    inspector_name = Column(String(50), nullable=True, comment='检验人姓名')
    inspect_time = Column(DateTime, nullable=True, comment='检验时间')
    inspect_result = Column(SmallInteger, nullable=True, comment='检验结果：0-待检，1-合格，2-不合格')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
