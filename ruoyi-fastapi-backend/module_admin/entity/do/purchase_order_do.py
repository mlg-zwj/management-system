from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseOrder(Base):
    """Purchase order table."""

    __tablename__ = 'purchase_order'
    __table_args__ = {'comment': '采购订单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    order_no = Column(String(50), nullable=False, unique=True, comment='订单号')
    request_id = Column(BigInteger, nullable=True, comment='采购申请单ID')
    request_no = Column(String(50), nullable=True, comment='申请单号')
    contract_id = Column(BigInteger, nullable=True, comment='合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    partner_id = Column(BigInteger, nullable=True, comment='供应商ID')
    partner_name = Column(String(200), nullable=True, comment='供应商名称')
    contact_person = Column(String(50), nullable=True, comment='联系人')
    contact_phone = Column(String(50), nullable=True, comment='联系电话')
    total_amount = Column(Numeric(12, 2), nullable=True, default=0, comment='订单总金额')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待确认，1-已确认，2-部分入库，3-已完成，4-已取消')
    order_date = Column(DateTime, nullable=True, comment='下单日期')
    expected_date = Column(DateTime, nullable=True, comment='预计到货日期')
    payment_status = Column(SmallInteger, nullable=True, default=0, comment='付款状态：0-未付款，1-部分付款，2-已付款')
    payment_amount = Column(Numeric(12, 2), nullable=True, default=0, comment='已付款金额')
    buyer_id = Column(BigInteger, nullable=True, comment='采购员ID')
    buyer_name = Column(String(50), nullable=True, comment='采购员姓名')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
