from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String
from sqlalchemy import Text

from config.database import Base


class ProjectNode(Base):
    """
    项目流程节点表
    """
    __tablename__ = 'project_node'
    __table_args__ = {'comment': '项目流程节点表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    project_id = Column(BigInteger, nullable=False, comment='项目ID')
    node_code = Column(String(50), nullable=True, comment='节点编码')
    node_name = Column(String(100), nullable=False, comment='节点名称')
    node_type = Column(String(50), nullable=True, comment='节点类型：设计/采购/加工/组装/试模/整修/入库')
    department_id = Column(BigInteger, nullable=True, comment='负责部门ID')
    assignee_id = Column(BigInteger, nullable=True, comment='负责人ID')
    plan_start_date = Column(DateTime, nullable=True, comment='计划开始日期')
    plan_end_date = Column(DateTime, nullable=True, comment='计划完成日期')
    actual_start_date = Column(DateTime, nullable=True, comment='实际开始日期')
    actual_end_date = Column(DateTime, nullable=True, comment='实际完成日期')
    status = Column(SmallInteger, nullable=True, default=0, comment='节点状态：0-未开始 1-进行中 2-完成 3-暂停 4-取消')
    progress = Column(Integer, nullable=True, default=0, comment='进度百分比(0-100)')
    sort_order = Column(Integer, nullable=True, default=0, comment='排序')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
