from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class EquipmentTimeWindowModel(BaseModel):
    """
    设备可用时间窗对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    equipment_id: int | None = Field(default=None, description='设备ID')
    start_time: time | None = Field(default=None, description='开始时间')
    end_time: time | None = Field(default=None, description='结束时间')
    time_window_type: str | None = Field(default=None, description='时间窗类型：正常班次/加班等')
    weekday: int | None = Field(default=None, description='星期几（1-7，1=周一）')
    description: str | None = Field(default=None, description='描述')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人ID')
    updated_by: int | None = Field(default=None, description='更新人ID')


class EquipmentTimeWindowQueryModel(EquipmentTimeWindowModel):
    """
    设备可用时间窗查询模型
    """
    pass


class EquipmentTimeWindowPageQueryModel(EquipmentTimeWindowQueryModel):
    """
    设备可用时间窗分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteEquipmentTimeWindowModel(BaseModel):
    """
    删除设备可用时间窗模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的设备可用时间窗ID列表')
