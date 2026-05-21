from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String

from config.database import Base


class SupplierSplitCategoryConfig(Base):
    __tablename__ = 'supplier_split_category_config'
    __table_args__ = {'comment': 'supplier split category config'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    supplier_id = Column(BigInteger, nullable=False, comment='supplier id')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    material_category = Column(String(50), nullable=False, comment='material category')
    category_name = Column(String(200), nullable=False, comment='category name')
    enabled = Column(SmallInteger, nullable=False, default=1, comment='enabled flag')
    priority_no = Column(Integer, nullable=True, comment='priority no')
    remark = Column(String(500), nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
    is_deleted = Column(SmallInteger, nullable=False, default=0, comment='is deleted')
