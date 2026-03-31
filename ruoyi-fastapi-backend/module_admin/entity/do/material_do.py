from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Material(Base):
    __tablename__ = 'material'
    __table_args__ = {'comment': '物料主数据表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    material_no = Column(String(50), nullable=False, unique=True, comment='物料编号')
    material_name = Column(String(200), nullable=False, comment='物料名称')
    category = Column(String(50), nullable=True, comment='类别')
    specification = Column(String(100), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='基本单位')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    stock_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='库存数量')
    safety_stock = Column(Numeric(10, 3), nullable=True, default=0, comment='安全库存')
    supplier_id = Column(BigInteger, nullable=True, comment='默认供应商ID')
    supplier_name = Column(String(100), nullable=True, comment='默认供应商名称')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
