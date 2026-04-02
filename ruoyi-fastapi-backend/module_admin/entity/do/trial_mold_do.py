from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class TrialMold(Base):
    __tablename__ = 'trial_mold'
    __table_args__ = {'comment': '试模记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    trial_no = Column(String(50), nullable=False, unique=True, comment='试模单号')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    trial_type = Column(String(20), nullable=True, comment='试模类型：first-首次试模，modify-改模试模，final-最终试模')
    trial_machine = Column(String(100), nullable=True, comment='试模机台')
    trial_material = Column(String(100), nullable=True, comment='试模材料')
    trial_quantity = Column(Integer, nullable=True, default=0, comment='试模数量')
    trial_date = Column(DateTime, nullable=True, comment='试模日期')
    status = Column(String(20), nullable=True, default='pending', comment='状态：pending-待试模，running-试模中，completed-试模成功，failed-试模失败')
    trial_result = Column(Text, nullable=True, comment='试模结果/问题描述')
    trial_params = Column(Text, nullable=True, comment='试模参数(JSON)')
    defect_description = Column(Text, nullable=True, comment='缺陷描述')
    improvement_suggestion = Column(Text, nullable=True, comment='改进建议')
    trial_by = Column(BigInteger, nullable=True, comment='试模人员ID')
    trial_by_name = Column(String(50), nullable=True, comment='试模人员姓名')
    confirm_by = Column(BigInteger, nullable=True, comment='确认人员ID')
    confirm_by_name = Column(String(50), nullable=True, comment='确认人员姓名')
    confirm_time = Column(DateTime, nullable=True, comment='确认时间')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='设计变更影响标记')
    design_change_impact_note = Column(Text, nullable=True, comment='设计变更影响说明')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')


class Delivery(Base):
    __tablename__ = 'delivery'
    __table_args__ = {'comment': '交付记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    delivery_no = Column(String(50), nullable=False, unique=True, comment='交付单号')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    contract_id = Column(BigInteger, nullable=True, comment='合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    customer_id = Column(BigInteger, nullable=True, comment='客户ID')
    customer_name = Column(String(200), nullable=True, comment='客户名称')
    delivery_date = Column(DateTime, nullable=True, comment='交付日期')
    delivery_type = Column(String(20), nullable=True, comment='交付类型：full-整模交付，partial-部分交付')
    receiver_name = Column(String(50), nullable=True, comment='签收人姓名')
    receiver_phone = Column(String(20), nullable=True, comment='签收人电话')
    receiver_address = Column(String(500), nullable=True, comment='签收地址')
    receive_time = Column(DateTime, nullable=True, comment='签收时间')
    delivery_by = Column(BigInteger, nullable=True, comment='交付人ID')
    delivery_by_name = Column(String(50), nullable=True, comment='交付人姓名')
    acceptance_result = Column(SmallInteger, nullable=True, comment='验收结果：0-不合格，1-合格')
    acceptance_remark = Column(Text, nullable=True, comment='验收备注')
    status = Column(String(20), nullable=True, default='pending', comment='状态：pending-待交付，delivered-已交付，received-已签收，returned-已退回')
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment='设计变更影响标记')
    design_change_impact_note = Column(Text, nullable=True, comment='设计变更影响说明')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
