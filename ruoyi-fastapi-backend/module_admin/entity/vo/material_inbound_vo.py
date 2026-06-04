from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel


class MaterialInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    inbound_no: str | None = Field(default=None, description='Inbound no')
    order_id: int | None = Field(default=None, description='Purchase order ID')
    order_no: str | None = Field(default=None, description='Purchase order no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    inbound_type: int | None = Field(default=None, description='Inbound type')
    processor_inbound_target: str | None = Field(default=None, description='Processor inbound target')
    total_quantity: float | None = Field(default=None, description='Total quantity')
    total_amount: float | None = Field(default=None, description='Total amount')
    status: int | None = Field(default=None, description='Status')
    inbound_date: datetime | None = Field(default=None, description='Inbound date')
    warehouse: str | None = Field(default=None, description='Warehouse')
    inspector_id: int | None = Field(default=None, description='Inspector ID')
    inspector_name: str | None = Field(default=None, description='Inspector name')
    inspect_time: datetime | None = Field(default=None, description='Inspect time')
    inspect_result: int | None = Field(default=None, description='Inspect result')
    remark: str | None = Field(default=None, description='Remark')
    assignment_status: str | None = Field(default=None, description='Assignment status')
    assignment_status_label: str | None = Field(default=None, description='Assignment status label')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Is deleted')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
    detail_list: List[MaterialInboundDetailModel] | None = Field(default=None, description='Detail list')


class MaterialInboundQueryModel(MaterialInboundModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class MaterialInboundPageQueryModel(MaterialInboundQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class DeleteMaterialInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='IDs')
