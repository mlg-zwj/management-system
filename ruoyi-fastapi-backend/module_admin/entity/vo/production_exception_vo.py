from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionExceptionMachineFaultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='机台故障明细 ID')
    exception_id: int | None = Field(default=None, description='异常主表 ID')
    resource_id: str | None = Field(default=None, description='主资源 ID')
    resource_name: str | None = Field(default=None, description='主资源名称')
    fault_start_time: datetime | None = Field(default=None, description='故障开始时间')
    fault_end_time: datetime | None = Field(default=None, description='故障结束时间')
    downtime_minutes: int | None = Field(default=None, description='停机时长（分钟）')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class ProductionExceptionMachineFaultSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    resource_id: str = Field(description='主资源 ID')
    fault_start_time: datetime = Field(description='故障开始时间')
    fault_end_time: datetime = Field(description='故障结束时间')
    remark: str | None = Field(default=None, description='备注')


class ProductionExceptionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    type: str | None = Field(default=None, description='异常类型')
    level: str | None = Field(default=None, description='严重程度')
    work_id: str | None = Field(default=None, description='工单')
    part_id: str | None = Field(default=None, description='零件')
    affected_resource: str | None = Field(default=None, description='影响资源/工序')
    description: str | None = Field(default=None, description='异常描述')
    est_hours: float | None = Field(default=None, description='预计处理工时')
    handle_type: str | None = Field(default=None, description='处理类型')
    status: str | None = Field(default=None, description='异常状态')
    handler: str | None = Field(default=None, description='处理人')
    resolution: str | None = Field(default=None, description='处理说明')
    created_at: datetime | None = Field(default=None, description='上报时间')
    closed_at: datetime | None = Field(default=None, description='关闭时间')
    source: str | None = Field(default=None, description='来源')
    lastmodified: datetime | None = Field(default=None, description='最后更新时间')
    machine_fault_detail: ProductionExceptionMachineFaultModel | None = Field(default=None, description='机台故障明细')


class ProductionExceptionListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description='搜索关键字')
    type: str | None = Field(default=None, description='异常类型')
    level: str | None = Field(default=None, description='严重程度')
    status: str | None = Field(default=None, description='异常状态')
    active_only: int = Field(default=0, description='仅查看未关闭异常')
    limit: int = Field(default=200, description='返回条数')


class ProductionExceptionSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    type: str = Field(description='异常类型')
    level: str = Field(default='normal', description='严重程度')
    work_id: str | None = Field(default=None, description='工单')
    part_id: str | None = Field(default=None, description='零件')
    affected_resource: str | None = Field(default=None, description='影响资源/工序')
    description: str = Field(description='异常描述')
    est_hours: float | None = Field(default=None, description='预计处理工时')
    handle_type: str | None = Field(default='manual_followup', description='处理类型')
    machine_fault_detail: ProductionExceptionMachineFaultSaveModel | None = Field(default=None, description='机台故障明细')


class ProductionExceptionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='异常记录 ID')
    action: str = Field(description='动作：process/progress/close')
    handler: str | None = Field(default=None, description='处理人')
    resolution: str | None = Field(default=None, description='处理说明')
