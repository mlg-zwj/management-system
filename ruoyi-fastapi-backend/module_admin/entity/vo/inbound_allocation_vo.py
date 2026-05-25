from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class InboundAllocationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = None
    inbound_id: int | None = None
    inbound_no: str | None = None
    inbound_detail_id: int | None = None
    source_type: str | None = None
    source_type_label: str | None = None
    ownership_mode_snapshot: str | None = None
    ownership_mode_label: str | None = None
    target_requirement_type: str | None = None
    target_requirement_type_label: str | None = None
    target_requirement_id: int | None = None
    material_requirement_id: int | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    unit: str | None = None
    allocated_quantity: Decimal | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    bom_id: int | None = None
    bom_no: str | None = None
    part_id: int | None = None
    part_name: str | None = None
    batch_no: str | None = None
    status: int | None = 0
    remark: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class InboundAllocationQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_id: int | None = None
    inbound_no: str | None = None
    inbound_detail_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    part_name: str | None = None
    target_requirement_type: str | None = None
    target_requirement_id: int | None = None
    status: int | None = None


class InboundAllocationPageQueryModel(InboundAllocationQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteInboundAllocationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str | None = None


class MoldBomRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    target_requirement_type: str | None = None
    target_requirement_type_label: str | None = None
    target_requirement_id: int | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    bom_id: int | None = None
    bom_no: str | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    unit: str | None = None
    required_quantity: Decimal | None = None
    purchased_quantity: Decimal | None = None
    allocated_quantity: Decimal | None = None
    shortage_quantity: Decimal | None = None


class AllocateToMoldModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_detail_id: int
    allocations: list[dict]


class ReleaseInboundToFreeStockModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_detail_id: int
    quantity: Decimal
    reason_type: str | None = None
    remark: str | None = None
    abnormal_flag: bool | None = False
