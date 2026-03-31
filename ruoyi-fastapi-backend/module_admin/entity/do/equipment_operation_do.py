from sqlalchemy import Column, BIGINT, SMALLINT, DateTime, func, Integer, Float, Text
from config.database import Base

class EquipmentOperation(Base):
    __tablename__ = "equipment_operation"

    id = Column(BIGINT, primary_key=True, autoincrement=True, comment="主键")
    equipment_id = Column(BIGINT, nullable=False, comment="设备ID")
    operation_id = Column(BIGINT, nullable=False, comment="工序ID")
    is_supported = Column(SMALLINT, default=1, comment="是否支持")
    processing_time = Column(Integer, comment="加工时间(分钟)")
    efficiency = Column(Float, default=1.0, comment="效率系数")
    setup_time = Column(Integer, comment="调机时间(分钟)")
    max_batch_size = Column(Integer, comment="最大批号")
    notes = Column(Text, comment="备注")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    is_deleted = Column(SMALLINT, default=0, comment="是否删除")
    created_by = Column(BIGINT, comment="创建者")
    updated_by = Column(BIGINT, comment="更新者")
