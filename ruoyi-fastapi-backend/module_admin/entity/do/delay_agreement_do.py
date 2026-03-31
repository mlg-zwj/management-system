from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class DelayAgreement(Base):
    """
    项目维度的延期协议表。
    """

    __tablename__ = 'delay_agreement'
    __table_args__ = {'comment': '延期协议表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    agreement_no = Column(String(50), nullable=False, unique=True, comment='协议编号')
    package_id = Column(BigInteger, nullable=True, comment='承接记录ID')
    package_no = Column(String(50), nullable=True, comment='承接单号')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_name = Column(String(200), nullable=True, comment='项目名称')
    contract_id = Column(BigInteger, nullable=True, comment='合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    delivery_change_id = Column(BigInteger, nullable=True, comment='交期变更ID')
    original_date = Column(Date, nullable=True, comment='原交期')
    new_date = Column(Date, nullable=True, comment='新交期')
    delay_days = Column(SmallInteger, nullable=True, comment='延期天数')
    delay_reason = Column(Text, nullable=False, comment='延期原因')
    responsibility_type = Column(String(50), nullable=True, comment='责任归属')
    deduction_amount = Column(Numeric(14, 2), nullable=True, comment='扣款金额')
    status = Column(SmallInteger, nullable=False, default=1, comment='状态：1-草稿 2-待确认 3-已生效 4-已完成 5-已关闭')
    sign_status = Column(SmallInteger, nullable=True, default=1, comment='签署状态：1-未签署 2-已签署')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
