from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class Contract(Base):
    """
    合同表
    """

    __tablename__ = 'contract'
    __table_args__ = {'comment': '合同表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    contract_no = Column(String(50), nullable=False, unique=True, comment='合同编号')
    contract_type = Column(SmallInteger, nullable=False, comment='合同类型')
    supplier_id = Column(BigInteger, nullable=False, comment='供应商ID')
    supplier_name = Column(String(100), nullable=False, comment='供应商名称')
    contract_name = Column(String(200), nullable=False, comment='合同名称')
    contract_amount = Column(Numeric(14, 2), nullable=True, comment='合同金额')
    sign_date = Column(DateTime, nullable=False, comment='签约日期')
    priority = Column(SmallInteger, nullable=True, comment='优先级')
    delivery_method = Column(SmallInteger, nullable=True, comment='交付方式')
    effective_date = Column(DateTime, nullable=True, comment='生效日期')
    earliest_delivery_date = Column(DateTime, nullable=True, comment='最早交付日期')
    latest_delivery_date = Column(DateTime, nullable=True, comment='最晚交付日期')
    status = Column(SmallInteger, nullable=False, comment='状态')
    file_url = Column(String(500), nullable=True, comment='附件地址')
    created_by = Column(BigInteger, nullable=False, comment='创建人ID')
    created_by_name = Column(String(100), nullable=False, comment='创建人名称')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    remark = Column(Text, nullable=True, comment='备注')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')


class ContractChange(Base):
    """
    合同变更表
    """

    __tablename__ = 'contract_change'
    __table_args__ = {'comment': '合同变更表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    contract_id = Column(BigInteger, nullable=False, comment='合同ID')
    change_type = Column(SmallInteger, nullable=False, comment='变更类型')
    change_reason = Column(String(500), nullable=True, comment='变更原因')
    change_amount = Column(Numeric(14, 2), nullable=True, comment='变更金额')
    change_date = Column(DateTime, nullable=True, comment='变更日期')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    file_url = Column(String(500), nullable=True, comment='附件地址')
    created_by = Column(BigInteger, nullable=False, comment='创建人ID')
    created_by_name = Column(String(100), nullable=False, comment='创建人名称')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')


class ContractPaymentPlan(Base):
    """
    合同付款计划表
    """

    __tablename__ = 'contract_payment_plan'
    __table_args__ = {'comment': '合同付款计划表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    contract_id = Column(BigInteger, nullable=False, comment='关联合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    payment_stage = Column(String(50), nullable=False, comment='付款阶段')
    stage_order = Column(Integer, nullable=False, comment='阶段顺序')
    payment_ratio = Column(Numeric(5, 2), nullable=True, comment='付款比例(%)')
    payment_amount = Column(Numeric(14, 2), nullable=True, comment='付款金额')
    payment_condition = Column(Text, nullable=True, comment='付款条件描述')
    payment_trigger = Column(String(100), nullable=True, comment='触发节点')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')


class PaymentRecord(Base):
    """
    付款记录表
    """

    __tablename__ = 'payment_record'
    __table_args__ = {'comment': '付款记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    payment_no = Column(String(50), nullable=False, unique=True, comment='付款单号')
    contract_id = Column(BigInteger, nullable=False, comment='关联合同ID')
    mold_id = Column(BigInteger, nullable=True, comment='关联模具ID')
    payment_plan_id = Column(BigInteger, nullable=True, comment='关联付款计划ID')
    payment_amount = Column(Numeric(14, 2), nullable=False, comment='付款金额')
    payment_date = Column(Date, nullable=True, comment='付款日期')
    payment_method = Column(String(50), nullable=True, comment='付款方式')
    payment_term = Column(Integer, nullable=True, comment='付款期限(月)')
    invoice_status = Column(SmallInteger, nullable=True, default=0, comment='发票状态')
    invoice_no = Column(String(50), nullable=True, comment='发票号')
    status = Column(String(20), nullable=True, default='pending', comment='状态')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
