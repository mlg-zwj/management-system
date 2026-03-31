from datetime import datetime, date

from sqlalchemy import BigInteger, Column, DateTime, Date, Integer, SmallInteger, String, Text

from config.database import Base


class DeliveryChange(Base):
    __tablename__ = 'delivery_change'
    __table_args__ = {'comment': '交期变更单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    change_no = Column(String(50), nullable=False, unique=True, comment='变更单号')
    contract_id = Column(BigInteger, nullable=True, comment='合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    project_name = Column(String(200), nullable=True, comment='项目名称')
    package_id = Column(BigInteger, nullable=True, comment='承接记录ID')
    package_no = Column(String(50), nullable=True, comment='承接单号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    change_type = Column(String(20), nullable=False, comment='变更类型')
    original_date = Column(Date, nullable=False, comment='原交期')
    new_date = Column(Date, nullable=False, comment='新交期')
    change_days = Column(Integer, nullable=True, comment='变更天数')
    reason = Column(Text, nullable=False, comment='变更原因')
    impact_assessment = Column(Text, nullable=True, comment='影响评估')
    status = Column(String(20), nullable=True, default='pending', comment='状态')
    approved_by = Column(BigInteger, nullable=True, comment='审批人')
    approved_at = Column(DateTime, nullable=True, comment='审批时间')
    approval_remark = Column(Text, nullable=True, comment='审批备注')
    created_by = Column(BigInteger, nullable=False, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
