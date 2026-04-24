from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WorkOrderMaterialReservationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='ID')
    work_order_id: int = Field(description='Work order ID')
    order_no: str | None = Field(default=None, description='Work order number')
    project_no: str | None = Field(default=None, description='Project number')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold number')
    part_id: int | None = Field(default=None, description='Part ID')
    part_no: str | None = Field(default=None, description='Part number')
    inbound_allocation_id: int | None = Field(default=None, description='Inbound allocation ID')
    allocation_source_type: str | None = Field(default=None, description='Allocation source type')
    ownership_mode_snapshot: str | None = Field(default=None, description='Ownership mode snapshot')
    target_requirement_type: str | None = Field(default=None, description='Target requirement type')
    target_requirement_id: int | None = Field(default=None, description='Target requirement ID')
    material_requirement_id: int | None = Field(default=None, description='Material requirement ID')
    bom_id: int | None = Field(default=None, description='BOM ID')
    batch_no: str | None = Field(default=None, description='Batch no')
    material_id: int = Field(description='Material ID')
    material_no: str | None = Field(default=None, description='Material number')
    material_name: str | None = Field(default=None, description='Material name')
    reserved_quantity: float = Field(description='Reserved quantity')
    released_quantity: float | None = Field(default=None, description='Released quantity')
    reservation_status: int | None = Field(default=0, description='Reservation status')
    release_reason: str | None = Field(default=None, description='Release reason')
    released_at: datetime | None = Field(default=None, description='Released at')
    released_by: int | None = Field(default=None, description='Released by')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=0, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
