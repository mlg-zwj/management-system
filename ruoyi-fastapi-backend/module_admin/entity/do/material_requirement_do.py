from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class MaterialRequirement(Base):
    """
    物料需求主表
    """

    __tablename__ = 'material_requirement'
    __table_args__ = {'comment': '物料需求主表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    scope_type = Column(String(30), nullable=False, comment='需求范围：part/shared_group/mold_common')
    shared_group_code = Column(String(50), nullable=True, comment='共料组编码')
    source_type = Column(String(50), nullable=True, comment='来源类型')
    source_job_id = Column(String(50), nullable=True, comment='远端job_id')
    source_subgraph_id = Column(String(100), nullable=True, comment='远端subgraph_id')
    board_part_code = Column(String(100), nullable=True, comment='拼料板零件编号')
    board_part_name = Column(String(200), nullable=True, comment='拼料板零件名称')
    material_id = Column(BigInteger, nullable=True, comment='本地物料ID')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    material_specification = Column(String(200), nullable=True, comment='物料规格')
    length = Column(Numeric(10, 3), nullable=True, comment='长度(mm)')
    width = Column(Numeric(10, 3), nullable=True, comment='宽度(mm)')
    height = Column(Numeric(10, 3), nullable=True, comment='高度(mm)')
    weight = Column(Numeric(10, 3), nullable=True, comment='重量(KG)')
    quantity = Column(Numeric(10, 3), nullable=True, comment='数量')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')


class MaterialRequirementPartLink(Base):
    """
    物料需求与零件关联表
    """

    __tablename__ = 'material_requirement_part_link'
    __table_args__ = {'comment': '物料需求与零件关联表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    requirement_id = Column(BigInteger, nullable=False, comment='物料需求ID')
    part_id = Column(BigInteger, nullable=False, comment='零件ID')
    source_part_code = Column(String(100), nullable=True, comment='来源零件编号')
    source_part_name = Column(String(200), nullable=True, comment='来源零件名称')
    share_ratio = Column(Numeric(10, 4), nullable=True, comment='分摊比例')
    required_quantity = Column(Numeric(10, 3), nullable=True, comment='该零件占用需求数量')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
