from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseRequest(Base):
    """
    采购申请单表
    """

    __tablename__ = "purchase_request"
    __table_args__ = {"comment": "采购申请单表"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="主键")
    request_no = Column(String(50), nullable=False, unique=True, comment="采购申请单号")
    request_type = Column(SmallInteger, nullable=True, default=1, comment="申请类型")
    title = Column(String(200), nullable=True, comment="采购申请标题")
    total_amount = Column(Numeric(12, 2), nullable=True, default=0, comment="总金额")
    status = Column(SmallInteger, nullable=True, default=0, comment="状态")
    applicant_id = Column(BigInteger, nullable=True, comment="申请人ID")
    applicant_name = Column(String(50), nullable=True, comment="申请人姓名")
    department = Column(String(100), nullable=True, comment="申请部门")
    expected_date = Column(DateTime, nullable=True, comment="期望到货日期")
    approval_id = Column(BigInteger, nullable=True, comment="审批人ID")
    approval_name = Column(String(50), nullable=True, comment="审批人姓名")
    approval_time = Column(DateTime, nullable=True, comment="审批时间")
    source_system = Column(String(50), nullable=True, comment="来源系统")
    source_type = Column(String(50), nullable=True, comment="来源类型")
    change_reason_type = Column(String(50), nullable=True, comment="变更主类型")
    change_reason_sub_type = Column(String(50), nullable=True, comment="变更子类型")
    change_reason_text = Column(String(500), nullable=True, comment="变更原因说明")
    urgency_level = Column(String(20), nullable=True, comment="紧急程度")
    source_file_name = Column(String(255), nullable=True, comment="来源文件名")
    remark = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="更新时间")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="删除标记")
    created_by = Column(BigInteger, nullable=True, comment="创建人")
    updated_by = Column(BigInteger, nullable=True, comment="更新人")
