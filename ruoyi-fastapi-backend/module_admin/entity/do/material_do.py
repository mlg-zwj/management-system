from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Material(Base):
    __tablename__ = 'material'
    __table_args__ = {'comment': '物料主数据表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='物料ID')
    material_no = Column(String(50), nullable=False, unique=True, comment='物料编号')
    material_name = Column(String(200), nullable=False, comment='物料名称')
    category = Column(String(50), nullable=True, comment='物料分类名称')
    material_type = Column(String(50), nullable=True, comment='物料类型')
    material_category = Column(String(50), nullable=True, comment='物料分类编码')
    inventory_mode = Column(String(50), nullable=True, comment='库存管理模式')
    ownership_mode = Column(String(50), nullable=True, comment='归属方式')
    is_standard = Column(SmallInteger, nullable=True, default=1, comment='是否标准物料')
    mold_id = Column(BigInteger, nullable=True, comment='绑定模具ID')
    part_id = Column(BigInteger, nullable=True, comment='绑定零件ID')
    inventory_identity_key = Column(String(300), nullable=True, comment='库存识别键')
    dimension_control_mode = Column(String(50), nullable=True, comment='尺寸管控模式')
    density = Column(Numeric(10, 4), nullable=True, comment='密度')
    specification = Column(String(100), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    stock_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='库存数量')
    safety_stock = Column(Numeric(10, 3), nullable=True, default=0, comment='安全库存')
    supplier_id = Column(BigInteger, nullable=True, comment='默认供应商ID')
    supplier_name = Column(String(100), nullable=True, comment='默认供应商名称')
    status = Column(String(20), nullable=True, default='active', comment='状态')
    disabled_reason = Column(String(500), nullable=True, comment='停用原因')
    disabled_at = Column(DateTime, nullable=True, comment='停用时间')
    disabled_by = Column(BigInteger, nullable=True, comment='停用人')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
