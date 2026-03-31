from sqlalchemy import Column, String, BIGINT, SMALLINT, DateTime, func
from config.database import Base

class EquipmentType(Base):
    __tablename__ = "md_equipment_type"

    id = Column(BIGINT, primary_key=True, autoincrement=True, comment="主键")
    type_no = Column(String(50), nullable=False, unique=True, comment="类型编号")
    type_name = Column(String(100), nullable=False, comment="类型名称")
    category = Column(String(50), comment="类别")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    is_deleted = Column(SMALLINT, default=0, comment="是否删除")
    created_by = Column(BIGINT, comment="创建者")
    updated_by = Column(BIGINT, comment="更新者")
