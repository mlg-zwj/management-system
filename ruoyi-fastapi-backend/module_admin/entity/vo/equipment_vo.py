from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class EquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: str | None = Field(default=None, description='primary key')
    equipment_code: str | None = Field(default=None, description='equipment code')
    category: str | None = Field(default=None, description='category')
    equipment_name: str | None = Field(default=None, description='equipment name')
    production_capacity: str | None = Field(default=None, description='production capacity')
    brand: str | None = Field(default=None, description='brand')
    system_software: str | None = Field(default=None, description='system software')
    travel_range: str | None = Field(default=None, description='travel range')
    model: str | None = Field(default=None, description='model')
    department: str | None = Field(default=None, description='department')
    status: int | None = Field(default=None, description='status: 1 normal, 2 maintenance, 3 disabled')
    commission_year_month: str | None = Field(default=None, description='commission year month')
    machining_accuracy: str | None = Field(default=None, description='machining accuracy')
    machining_range: str | None = Field(default=None, description='machining range')
    supported_process_types: list[str] = Field(default_factory=list, description='supported process codes')
    supported_process_labels: list[str] = Field(default_factory=list, description='supported process labels')
    supported_process_display: str | None = Field(default=None, description='supported process display')
    has_active_fault: bool = Field(default=False, description='whether the equipment is in an active fault window')
    active_fault_start_time: datetime | None = Field(default=None, description='active fault start time')
    active_fault_end_time: datetime | None = Field(default=None, description='active fault end time')
    latest_fault_start_time: datetime | None = Field(default=None, description='latest fault start time')
    latest_fault_end_time: datetime | None = Field(default=None, description='latest fault end time')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    remark: str | None = Field(default=None, description='remark')
    is_deleted: int | None = Field(default=None, description='is deleted')


class EquipmentQueryModel(EquipmentModel):
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class EquipmentPageQueryModel(EquipmentQueryModel):
    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')


class EquipmentExportModel(EquipmentPageQueryModel):
    export_scope: str | None = Field(default='all', description='export scope: page, selected, all')
    ids: str | None = Field(default=None, description='selected id list')


class DeleteEquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='ids to delete')
