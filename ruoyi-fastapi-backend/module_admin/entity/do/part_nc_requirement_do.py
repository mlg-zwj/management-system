from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String

from config.database import Base


class PartNcRequirement(Base):
    """
    零件程序单需求表
    """

    __tablename__ = 'part_nc_requirement'

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment='主键')
    part_id = Column(BigInteger, nullable=False, comment='零件ID')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID')
    requirement_type = Column(String(30), nullable=False, default='nc_program', comment='需求类型')
    requirement_code = Column(String(30), nullable=False, comment='需求编码')
    required_flag = Column(SmallInteger, nullable=True, default=1, comment='是否必需（0否 1是）')
    source_type = Column(String(30), nullable=True, default='manual', comment='来源类型')
    source_code = Column(String(50), nullable=True, comment='来源字段编码')
    source_value = Column(String(100), nullable=True, comment='来源原始值')
    remark = Column(String(500), nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
