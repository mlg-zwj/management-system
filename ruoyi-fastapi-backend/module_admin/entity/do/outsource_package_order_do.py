from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class OutsourcePackageOrder(Base):
    """
    项目维度的外部整套承接记录。
    """

    __tablename__ = 'outsource_package_order'
    __table_args__ = {'comment': '外部整套承接记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    package_no = Column(String(50), nullable=False, unique=True, comment='承接单号')
    package_name = Column(String(200), nullable=False, comment='承接名称')
    project_id = Column(BigInteger, nullable=False, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    project_name = Column(String(200), nullable=True, comment='项目名称')
    is_outsource_snapshot = Column(SmallInteger, nullable=True, default=1, comment='项目是否委外快照：0否1是')
    outsource_type_snapshot = Column(String(20), nullable=True, comment='项目委外类型快照')
    contract_id = Column(BigInteger, nullable=True, comment='采购合同ID')
    contract_no = Column(String(50), nullable=True, comment='采购合同编号')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商ID')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称')
    responsible_user_id = Column(BigInteger, nullable=True, comment='责任人ID')
    responsible_user_name = Column(String(100), nullable=True, comment='责任人姓名')
    status = Column(SmallInteger, nullable=False, default=1, comment='状态：1-待启动 2-进行中 3-待确认 4-已完成 5-已关闭')
    current_node = Column(String(50), nullable=False, default='init', comment='当前节点')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记：0存在1删除')
