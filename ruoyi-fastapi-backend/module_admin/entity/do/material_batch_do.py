from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class MaterialBatch(Base):
    """
    物料批次表
    """
    __tablename__ = 'material_batch'
    __table_args__ = {'comment': '物料批次表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    batch_no = Column(String(50), nullable=False, unique=True, comment='批次号')
    material_id = Column(BigInteger, nullable=False, comment='物料ID')
    material_no = Column(String(50), nullable=True, comment='物料编号')
    material_name = Column(String(200), nullable=True, comment='物料名称')
    specification = Column(String(200), nullable=True, comment='规格型号')
    unit = Column(String(20), nullable=True, comment='单位')
    quantity = Column(Numeric(10, 3), nullable=True, comment='批次数量')
    remaining_quantity = Column(Numeric(10, 3), nullable=True, comment='剩余数量')
    unit_price = Column(Numeric(10, 2), nullable=True, comment='单价')
    partner_id = Column(BigInteger, nullable=True, comment='供应商ID')
    partner_name = Column(String(200), nullable=True, comment='供应商名称')
    supplier_batch_no = Column(String(50), nullable=True, comment='供应商批次号')
    inbound_id = Column(BigInteger, nullable=True, comment='入库单ID')
    inbound_no = Column(String(50), nullable=True, comment='入库单号')
    production_date = Column(DateTime, nullable=True, comment='生产日期')
    expiry_date = Column(DateTime, nullable=True, comment='有效期')
    warehouse = Column(String(100), nullable=True, comment='存放仓库')
    location = Column(String(100), nullable=True, comment='存放位置')
    status = Column(String(20), nullable=True, default='available', comment='状态：available-可用，locked-锁定，depleted-耗尽')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
