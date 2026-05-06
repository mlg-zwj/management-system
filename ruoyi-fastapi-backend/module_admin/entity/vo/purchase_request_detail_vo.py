from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="Primary key")
    request_id: int | None = Field(default=None, description="Purchase request ID")
    request_no: str | None = Field(default=None, description="Purchase request no")
    material_requirement_id: int | None = Field(default=None, description="Material requirement ID")
    scope_type: str | None = Field(default=None, description="Requirement scope type")
    shared_group_code: str | None = Field(default=None, description="Shared group code")
    board_part_code: str | None = Field(default=None, description="Board part code")
    board_part_name: str | None = Field(default=None, description="Board part name")
    length: float | None = Field(default=None, description="Length mm")
    width: float | None = Field(default=None, description="Width mm")
    height: float | None = Field(default=None, description="Height mm")
    weight: float | None = Field(default=None, description="Weight kg")
    bom_id: int | None = Field(default=None, description="BOM ID")
    material_id: int | None = Field(default=None, description="Material ID")
    material_no: str | None = Field(default=None, description="Material no")
    material_name: str | None = Field(default=None, description="Material name")
    specification: str | None = Field(default=None, description="Specification")
    material_mark: str | None = Field(default=None, description="Material mark")
    material_type: str | None = Field(default=None, description="Material type")
    brand: str | None = Field(default=None, description="Brand")
    post_treatment: str | None = Field(default=None, description="Post treatment")
    unit: str | None = Field(default=None, description="Unit")
    quantity: float | None = Field(default=None, description="Quantity")
    unit_price: float | None = Field(default=None, description="Unit price")
    total_price: float | None = Field(default=None, description="Total price")
    material_category: str | None = Field(default=None, description="Material category")
    procurement_strategy: str | None = Field(default=None, description="Procurement strategy")
    supplier_id: int | None = Field(default=None, description="Supplier ID")
    supplier_name: str | None = Field(default=None, description="Supplier name")
    supplier_source: str | None = Field(default=None, description="Supplier source")
    supplier_confirmed_flag: int | None = Field(default=None, description="Supplier confirmed flag")
    need_supplier_ranking: int | None = Field(default=None, description="Need supplier ranking")
    selection_rule_version: str | None = Field(default=None, description="Selection rule version")
    final_price_source: str | None = Field(default=None, description="Final price source")
    mold_id: int | None = Field(default=None, description="Mold ID")
    mold_no: str | None = Field(default=None, description="Mold no")
    part_id: int | None = Field(default=None, description="Part ID")
    part_name: str | None = Field(default=None, description="Part name")
    ordered_quantity: float | None = Field(default=None, description="Ordered quantity")
    inbound_quantity: float | None = Field(default=None, description="Inbound quantity")
    status: int | None = Field(default=None, description="Status")
    design_change_impact_flag: int | None = Field(default=None, description="Design change impact flag")
    design_change_impact_note: str | None = Field(default=None, description="Design change impact note")
    remark: str | None = Field(default=None, description="Remark")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    created_by: int | None = Field(default=None, description="Created by")
    updated_by: int | None = Field(default=None, description="Updated by")


class PurchaseRequestDetailQueryModel(PurchaseRequestDetailModel):
    begin_time: str | None = Field(default=None, description="Begin time")
    end_time: str | None = Field(default=None, description="End time")


class PurchaseRequestDetailPageQueryModel(PurchaseRequestDetailQueryModel):
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class DeletePurchaseRequestDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description="IDs to delete")
