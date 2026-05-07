from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionExceptionMachineFaultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Machine fault detail ID')
    exception_id: int | None = Field(default=None, description='Production exception ID')
    resource_id: str | None = Field(default=None, description='Resource ID')
    resource_name: str | None = Field(default=None, description='Resource name')
    fault_start_time: datetime | None = Field(default=None, description='Fault start time')
    fault_end_time: datetime | None = Field(default=None, description='Fault end time')
    downtime_minutes: int | None = Field(default=None, description='Downtime minutes')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class ProductionExceptionMachineFaultSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    resource_id: str = Field(description='Resource ID')
    fault_start_time: datetime = Field(description='Fault start time')
    fault_end_time: datetime = Field(description='Fault end time')
    remark: str | None = Field(default=None, description='Remark')


class ProductionExceptionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    type: str | None = Field(default=None, description='Exception type')
    level: str | None = Field(default=None, description='Severity level')
    work_order_id: int | None = Field(default=None, description='Work order ID')
    work_id: str | None = Field(default=None, description='Work order no')
    part_id: str | None = Field(default=None, description='Part no')
    affected_resource: str | None = Field(default=None, description='Affected resource')
    description: str | None = Field(default=None, description='Description')
    est_hours: float | None = Field(default=None, description='Estimated hours')
    handle_type: str | None = Field(default=None, description='Handle type')
    status: str | None = Field(default=None, description='Status')
    handler: str | None = Field(default=None, description='Handler')
    resolution: str | None = Field(default=None, description='Resolution')
    created_at: datetime | None = Field(default=None, description='Created at')
    closed_at: datetime | None = Field(default=None, description='Closed at')
    source: str | None = Field(default=None, description='Source')
    lastmodified: datetime | None = Field(default=None, description='Last modified')
    machine_fault_detail: ProductionExceptionMachineFaultModel | None = Field(default=None, description='Machine fault detail')


class ProductionExceptionListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description='Keyword')
    type: str | None = Field(default=None, description='Exception type')
    level: str | None = Field(default=None, description='Severity level')
    status: str | None = Field(default=None, description='Status')
    active_only: int = Field(default=0, description='Only active rows')
    limit: int = Field(default=200, description='Row limit')


class ProductionExceptionSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    type: str = Field(description='Exception type')
    level: str = Field(default='normal', description='Severity level')
    work_order_id: int | None = Field(default=None, description='Work order ID')
    work_id: str | None = Field(default=None, description='Work order no')
    part_id: str | None = Field(default=None, description='Part no')
    affected_resource: str | None = Field(default=None, description='Affected resource')
    description: str = Field(description='Description')
    est_hours: float | None = Field(default=None, description='Estimated hours')
    handle_type: str | None = Field(default='manual_followup', description='Handle type')
    machine_fault_detail: ProductionExceptionMachineFaultSaveModel | None = Field(default=None, description='Machine fault detail')


class ProductionExceptionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Exception ID')
    action: str = Field(description='Action: process/progress/close')
    handler: str | None = Field(default=None, description='Handler')
    resolution: str | None = Field(default=None, description='Resolution')
