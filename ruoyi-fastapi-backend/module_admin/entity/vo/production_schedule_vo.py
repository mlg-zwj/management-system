from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='primary key')
    schedule_no: str | None = Field(default=None, description='schedule no')
    schedule_date: datetime | None = Field(default=None, description='schedule date')
    schedule_time: datetime | None = Field(default=None, description='schedule time')
    status: str | None = Field(default='draft', description='status')
    total_molds: int | None = Field(default=0, description='total molds')
    total_hours: Decimal | None = Field(default=0, description='total hours')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProductionScheduleQueryModel(ProductionScheduleModel):
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class ProductionSchedulePageQueryModel(ProductionScheduleQueryModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class DeleteProductionScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='ids')


class ProductionScheduleDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='primary key')
    schedule_id: int | None = Field(default=None, description='schedule id')
    mold_id: int | None = Field(default=None, description='mold id')
    mold_no: str | None = Field(default=None, description='mold no')
    mold_name: str | None = Field(default=None, description='mold name')
    part_id: int | None = Field(default=None, description='part id')
    part_no: str | None = Field(default=None, description='part no')
    part_name: str | None = Field(default=None, description='part name')
    process_id: int | None = Field(default=None, description='process id')
    process_name: str | None = Field(default=None, description='process name')
    operation_id: int | None = Field(default=None, description='operation id')
    operation_name: str | None = Field(default=None, description='operation name')
    equipment_id: int | None = Field(default=None, description='equipment id')
    equipment_name: str | None = Field(default=None, description='equipment name')
    worker_id: int | None = Field(default=None, description='worker id')
    worker_name: str | None = Field(default=None, description='worker name')
    priority: int | None = Field(default=0, description='priority')
    planned_start_time: datetime | None = Field(default=None, description='planned start time')
    planned_end_time: datetime | None = Field(default=None, description='planned end time')
    actual_start_time: datetime | None = Field(default=None, description='actual start time')
    actual_end_time: datetime | None = Field(default=None, description='actual end time')
    status: str | None = Field(default='pending', description='status')
    hours: Decimal | None = Field(default=None, description='hours')
    design_change_impact_flag: int | None = Field(default=0, description='design change impact flag')
    design_change_impact_note: str | None = Field(default=None, description='design change impact note')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProductionScheduleDetailQueryModel(ProductionScheduleDetailModel):
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class ProductionScheduleDetailPageQueryModel(ProductionScheduleDetailQueryModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class MoldForScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='mold id')
    mold_no: str | None = Field(default=None, description='mold no')
    mold_name: str | None = Field(default=None, description='mold name')
    project_id: int | None = Field(default=None, description='project id')
    project_name: str | None = Field(default=None, description='project name')
    material_complete: int | None = Field(default=0, description='material complete')
    material_complete_date: datetime | None = Field(default=None, description='material complete date')
    priority: int | None = Field(default=0, description='priority')
    planned_end_time: datetime | None = Field(default=None, description='planned end time')
    status: str | None = Field(default=None, description='status')


class AutoScheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    schedule_id: int | None = Field(default=None, description='schedule id')
    mold_ids: list[int] | None = Field(default=None, description='mold ids')
    part_ids: list[int] | None = Field(default=None, description='part ids')
    start_time: datetime | None = Field(default=None, description='start time')


class BackwardScheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    schedule_id: int | None = Field(default=None, description='schedule id')
    mold_ids: list[int] | None = Field(default=None, description='mold ids')
    part_ids: list[int] | None = Field(default=None, description='part ids')
    delivery_date: date | None = Field(default=None, description='delivery date')


class ScheduledTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    part_id: int = Field(description='part id')
    part_no: str = Field(description='part no')
    part_name: str = Field(description='part name')
    mold_id: int = Field(description='mold id')
    mold_no: str = Field(description='mold no')
    mold_name: str = Field(description='mold name')
    operation_id: int = Field(description='operation id')
    operation_no: str = Field(description='operation no')
    operation_name: str = Field(description='operation name')
    process_id: int = Field(description='process id')
    process_name: str = Field(description='process name')
    estimated_hours: Decimal = Field(description='estimated hours')
    priority: int = Field(default=3, description='priority')
    delivery_date: date | None = Field(default=None, description='delivery date')
    sequence: int = Field(default=0, description='sequence')
    planned_start_time: datetime | None = Field(default=None, description='planned start time')
    planned_end_time: datetime | None = Field(default=None, description='planned end time')
    assigned_equipment_id: int | None = Field(default=None, description='assigned equipment id')
    assigned_equipment_name: str | None = Field(default=None, description='assigned equipment name')


class ScheduleConflictModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    part_no: str | None = Field(default=None, description='part no')
    operation_name: str | None = Field(default=None, description='operation name')
    reason: str | None = Field(default=None, description='reason')


class ScheduleResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    success: bool = Field(description='success')
    tasks: list[ScheduledTaskModel] = Field(default_factory=list, description='tasks')
    conflicts: list[ScheduleConflictModel] = Field(default_factory=list, description='conflicts')
    message: str = Field(default='', description='message')


class GanttTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    id: str = Field(description='task id')
    part_no: str = Field(description='part no')
    part_name: str = Field(description='part name')
    mold_no: str = Field(description='mold no')
    operation_name: str = Field(description='operation name')
    start: str | None = Field(default=None, description='start')
    end: str | None = Field(default=None, description='end')
    priority: int = Field(default=3, description='priority')


class GanttEquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    name: str = Field(description='equipment name')
    tasks: list[GanttTaskModel] = Field(default_factory=list, description='tasks')


class GanttDataModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    equipment: list[GanttEquipmentModel] = Field(default_factory=list, description='equipment')
    total_tasks: int = Field(default=0, description='total tasks')
    start_time: str | None = Field(default=None, description='start time')
    end_time: str | None = Field(default=None, description='end time')
