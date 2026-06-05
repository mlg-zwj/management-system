from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WarehouseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='primary key')
    warehouse_no: str | None = Field(default=None, description='warehouse no')
    warehouse_name: str | None = Field(default=None, description='warehouse name')
    warehouse_type: int | None = Field(default=1, description='legacy warehouse type')
    warehouse_kind: str | None = Field(default='physical', description='physical/virtual')
    business_scope: str | None = Field(default='general', description='material/part/general')
    default_inventory_type: str | None = Field(default=None, description='semi_finished/finished')
    location_enabled: int | None = Field(default=1, description='0/1')
    is_system: int | None = Field(default=0, description='0/1')
    location: str | None = Field(default=None, description='warehouse location')
    manager_id: int | None = Field(default=None, description='manager id')
    manager_name: str | None = Field(default=None, description='manager name')
    phone: str | None = Field(default=None, description='phone')
    status: int | None = Field(default=1, description='status')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='soft delete flag')


class WarehouseQueryModel(WarehouseModel):
    warehouse_type: int | None = Field(default=None, description='legacy warehouse type')
    warehouse_kind: str | None = Field(default=None, description='physical/virtual')
    business_scope: str | None = Field(default=None, description='material/part/general')
    default_inventory_type: str | None = Field(default=None, description='semi_finished/finished')
    status: int | None = Field(default=None, description='status')
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class WarehousePageQueryModel(WarehouseQueryModel):
    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')


class DeleteWarehouseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='ids')
