from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionExceptionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    type: str | None = Field(default=None, description='异常类型')
    level: str | None = Field(default=None, description='严重程度')
    affected_resource: str | None = Field(default=None, description='影响资源/工序')
    description: str | None = Field(default=None, description='异常描述')
    est_hours: float | None = Field(default=None, description='预计处理工时')
    status: str | None = Field(default=None, description='异常状态')
    handler: str | None = Field(default=None, description='处理人')
    resolution: str | None = Field(default=None, description='处理说明')
    created_at: datetime | None = Field(default=None, description='上报时间')
    closed_at: datetime | None = Field(default=None, description='关闭时间')
    source: str | None = Field(default=None, description='来源')
    lastmodified: datetime | None = Field(default=None, description='最后更新时间')


class ProductionExceptionListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description='搜索关键字')
    type: str | None = Field(default=None, description='异常类型')
    level: str | None = Field(default=None, description='严重程度')
    status: str | None = Field(default=None, description='异常状态')
    active_only: int = Field(default=1, description='仅查看未关闭异常')
    limit: int = Field(default=200, description='返回条数')


class ProductionExceptionSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    type: str = Field(description='异常类型')
    level: str = Field(default='normal', description='严重程度')
    affected_resource: str | None = Field(default=None, description='影响资源/工序')
    description: str = Field(description='异常描述')
    est_hours: float | None = Field(default=None, description='预计处理工时')


class ProductionExceptionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='异常记录ID')
    action: str = Field(description='动作：process/progress/close')
    handler: str | None = Field(default=None, description='处理人')
    resolution: str | None = Field(default=None, description='处理说明')
