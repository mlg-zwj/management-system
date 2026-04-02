from datetime import date, datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class DesignChange(Base):
    """
    设计变更申请单表
    """

    __tablename__ = 'design_change'
    __table_args__ = {'comment': '设计变更申请单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    change_no = Column(String(50), nullable=False, unique=True, comment='设计变更单号')
    change_name = Column(String(200), nullable=False, comment='设计变更名称')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    package_id = Column(BigInteger, nullable=True, comment='承接记录ID')
    package_no = Column(String(50), nullable=True, comment='承接单号')
    contract_id = Column(BigInteger, nullable=True, comment='关联合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    mold_id = Column(BigInteger, nullable=True, comment='关联模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    part_id = Column(BigInteger, nullable=True, comment='关联零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(200), nullable=True, comment='零件名称')
    process_id = Column(BigInteger, nullable=True, comment='关联工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    change_type = Column(SmallInteger, nullable=False, comment='设计变更类型')
    change_source = Column(String(50), nullable=True, comment='设计变更来源')
    urgency = Column(SmallInteger, nullable=True, comment='紧急程度')
    reason = Column(Text, nullable=False, comment='设计变更原因')
    change_content = Column(Text, nullable=False, comment='设计变更内容描述')
    impact_analysis = Column(Text, nullable=True, comment='影响分析')
    estimated_cost = Column(Numeric(14, 2), nullable=True, comment='预估费用')
    estimated_days = Column(SmallInteger, nullable=True, comment='预估工期影响(天)')
    fee_type = Column(SmallInteger, nullable=True, comment='费用承担')
    status = Column(SmallInteger, nullable=False, default=1, comment='状态')
    applicant_id = Column(BigInteger, nullable=False, comment='申请人ID')
    applicant_name = Column(String(50), nullable=False, comment='申请人姓名')
    apply_date = Column(Date, nullable=False, comment='申请日期')
    reviewer_id = Column(BigInteger, nullable=True, comment='评审人ID')
    review_date = Column(Date, nullable=True, comment='评审日期')
    review_comment = Column(Text, nullable=True, comment='评审意见')
    confirmer_id = Column(BigInteger, nullable=True, comment='客户确认人ID')
    confirm_date = Column(Date, nullable=True, comment='确认日期')
    file_url = Column(String(500), nullable=True, comment='设计变更文件地址')
    generated_contract_change_id = Column(BigInteger, nullable=True, comment='生成的合同变更记录ID')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=False, comment='创建人ID')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
