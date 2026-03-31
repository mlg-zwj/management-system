from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from datetime import datetime
from typing import Optional


class EquipmentOperationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    equipment_id: Optional[int] = None
    operation_id: Optional[int] = None
    operation_name: Optional[str] = None
    is_supported: Optional[int] = None
    processing_time: Optional[int] = None
    efficiency: Optional[float] = None
    setup_time: Optional[int] = None
    max_batch_size: Optional[int] = None
    notes: Optional[str] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EquipmentOperationPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    equipment_id: Optional[int] = Field(default=None, description='设备ID')
    operation_id: Optional[int] = Field(default=None, description='工序ID')
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteEquipmentOperationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='需要删除的设备-工序关联ID')
