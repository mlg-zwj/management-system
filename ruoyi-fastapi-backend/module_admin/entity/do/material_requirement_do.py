from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class MaterialRequirement(Base):
    """???????"""

    __tablename__ = 'material_requirement'
    __table_args__ = {'comment': '??????'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='??ID')
    mold_id = Column(BigInteger, nullable=False, comment='??ID')
    part_id = Column(BigInteger, nullable=True, comment='??ID')
    scope_type = Column(String(30), nullable=False, comment='?????part/shared_group/mold_common')
    shared_group_code = Column(String(50), nullable=True, comment='?????')
    source_type = Column(String(50), nullable=True, comment='????')
    source_job_id = Column(String(50), nullable=True, comment='??job_id')
    source_subgraph_id = Column(String(100), nullable=True, comment='??subgraph_id')
    board_part_code = Column(String(100), nullable=True, comment='??????')
    board_part_name = Column(String(200), nullable=True, comment='??????')
    material_id = Column(BigInteger, nullable=True, comment='????ID')
    material_no = Column(String(100), nullable=True, comment='??????')
    material_name = Column(String(200), nullable=True, comment='????')
    material_category = Column(String(50), nullable=True, comment='????')
    material_specification = Column(String(200), nullable=True, comment='????')
    unit = Column(String(20), nullable=True, comment='??')
    board_type_label = Column(String(50), nullable=True, comment='?????')
    inventory_identity_key = Column(String(300), nullable=True, comment='?????')
    length = Column(Numeric(10, 3), nullable=True, comment='??(mm)')
    width = Column(Numeric(10, 3), nullable=True, comment='??(mm)')
    height = Column(Numeric(10, 3), nullable=True, comment='??(mm)')
    weight = Column(Numeric(10, 3), nullable=True, comment='??(KG)')
    quantity = Column(Numeric(10, 3), nullable=True, comment='??')
    remark = Column(Text, nullable=True, comment='??')
    created_by = Column(BigInteger, nullable=True, comment='???')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='????')
    updated_by = Column(BigInteger, nullable=True, comment='???')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='????')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='????')


class MaterialRequirementPartLink(Base):
    """???????????"""

    __tablename__ = 'material_requirement_part_link'
    __table_args__ = {'comment': '??????????'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='??ID')
    requirement_id = Column(BigInteger, nullable=False, comment='????ID')
    part_id = Column(BigInteger, nullable=False, comment='??ID')
    source_part_code = Column(String(100), nullable=True, comment='??????')
    source_part_name = Column(String(200), nullable=True, comment='??????')
    share_ratio = Column(Numeric(10, 4), nullable=True, comment='????')
    required_quantity = Column(Numeric(10, 3), nullable=True, comment='????')
    created_by = Column(BigInteger, nullable=True, comment='???')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='????')
    updated_by = Column(BigInteger, nullable=True, comment='???')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='????')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='????')
