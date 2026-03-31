from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class MaterialCheckDetail(Base):
    """
    物料齐套检查明细表
    """
    __tablename__ = 'material_check_detail'
    __table_args__ = {'comment': '物料齐套检查明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    record_id = Column(BigInteger, nullable=False, comment='检查记录ID')
    check_no = Column(String(50), nullable=True, comment='检查单号')
    bom_id = Column(BigInteger, nullable=True, comment='BOM ID')
    material_id = Column(BigInteger, nullable=True, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    required_quantity = Column(Numeric(10, 3), nullable=True, comment='需求数量')
    available_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='可用库存')
    shortage_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='缺料数量')
    is_complete = Column(SmallInteger, nullable=True, default=0, comment='是否齐套：0-否，1-是')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
