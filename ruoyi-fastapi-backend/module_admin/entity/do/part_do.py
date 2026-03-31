from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String
from config.database import Base


class Part(Base):
    """
    零件表
    """
    __tablename__ = 'part'
    __table_args__ = {'comment': '零件表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    part_no = Column(String(50), nullable=False, unique=True, comment='零件编号')
    part_name = Column(String(200), nullable=False, comment='零件名称')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    process_id = Column(String(32), nullable=True, comment='工艺路线ID')
    process_name = Column(String(32), nullable=True, comment='工艺路线名字')
    category = Column(String(50), nullable=True, comment='零件类别')
    material = Column(String(100), nullable=True, comment='材料')
    weight = Column(Numeric(10, 2), nullable=True, comment='重量(KG)')
    dimension = Column(String(100), nullable=True, comment='尺寸规格')
    drawing_no = Column(String(50), nullable=True, comment='图号')
    drawing_version = Column(String(20), nullable=True, comment='图纸版本')
    hardness = Column(String(50), nullable=True, comment='硬度要求')
    surface_treatment = Column(String(100), nullable=True, comment='表面处理')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    length = Column(Numeric(10, 2), nullable=True, comment='长(mm)')
    width = Column(Numeric(10, 2), nullable=True, comment='宽(mm)')
    height = Column(Numeric(10, 2), nullable=True, comment='高(mm)')
    quantity = Column(Integer, nullable=True, default=1, comment='需求数量')
    completed_quantity = Column(Integer, nullable=True, comment='已完成数量')
    status = Column(String(20), nullable=True, comment='状态：pending/machining/completed')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
