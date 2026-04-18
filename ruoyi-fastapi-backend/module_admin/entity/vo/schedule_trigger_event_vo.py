from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ScheduleTriggerEventModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    event_type: str | None = Field(default=None, description='事件类型')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    source_type: str | None = Field(default=None, description='来源类型')
    source_id: int | None = Field(default=None, description='来源单据ID')
    source_no: str | None = Field(default=None, description='来源单据编号')
    status: str | None = Field(default='pending', description='状态：pending/handled/ignored')
    remark: str | None = Field(default=None, description='说明')
    handled_by: int | None = Field(default=None, description='处理人')
    handled_at: datetime | None = Field(default=None, description='处理时间')
    handled_remark: str | None = Field(default=None, description='处理说明')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class ScheduleTriggerEventQueryModel(ScheduleTriggerEventModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ScheduleTriggerEventPageQueryModel(ScheduleTriggerEventQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class ScheduleTriggerEventHandleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    handled_remark: str | None = Field(default=None, description='处理说明')
