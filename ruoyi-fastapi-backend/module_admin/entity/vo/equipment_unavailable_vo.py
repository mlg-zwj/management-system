from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from datetime import datetime
from typing import Optional


class EquipmentUnavailableModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    unavailable_id: Optional[int] = None
    equipment_id: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    type: Optional[str] = None
    is_hard_constraint: Optional[bool] = True
    status: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EquipmentUnavailablePageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    equipment_id: Optional[int] = Field(default=None, description='设备ID')
    type: Optional[str] = Field(default=None, description='不可用类型')
    status: Optional[str] = Field(default=None, description='状态')
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteEquipmentUnavailableModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='需要删除的设备不可用区间ID')
