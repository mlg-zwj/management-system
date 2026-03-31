from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Assembly(Base):
    """
    组装管理表
    """
    __tablename__ = 'assembly'
    __table_args__ = {'comment': '组装管理表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    assembly_no = Column(String(50), nullable=False, unique=True, comment='组装单号')
    assembly_name = Column(String(200), nullable=False, comment='组装名称')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待组装，1-组装中，2-已完成，3-已取消')
    priority = Column(SmallInteger, nullable=True, default=0, comment='优先级')
    planned_start_time = Column(DateTime, nullable=True, comment='计划开始时间')
    planned_end_time = Column(DateTime, nullable=True, comment='计划完成时间')
    actual_start_time = Column(DateTime, nullable=True, comment='实际开始时间')
    actual_end_time = Column(DateTime, nullable=True, comment='实际完成时间')
    progress = Column(SmallInteger, nullable=True, default=0, comment='进度百分比')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
