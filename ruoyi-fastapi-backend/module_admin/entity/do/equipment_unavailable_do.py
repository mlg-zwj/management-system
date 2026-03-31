from sqlalchemy import Column, BIGINT, SMALLINT, DateTime, func, String, Boolean, Text
from config.database import Base

class EquipmentUnavailable(Base):
    __tablename__ = "equipment_unavailable"

    unavailable_id = Column(BIGINT, primary_key=True, autoincrement=True, comment="主键")
    equipment_id = Column(BIGINT, nullable=False, comment="设备ID")
    start_time = Column(DateTime, nullable=False, comment="开始时间")
    end_time = Column(DateTime, nullable=False, comment="结束时间")
    type = Column(String(50), comment="不可用类型")
    is_hard_constraint = Column(Boolean, default=True, comment="是否硬约束")
    status = Column(String(50), comment="状态")
    description = Column(Text, comment="描述")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    is_deleted = Column(SMALLINT, default=0, comment="是否删除")
    created_by = Column(BIGINT, comment="创建者")
    updated_by = Column(BIGINT, comment="更新者")
