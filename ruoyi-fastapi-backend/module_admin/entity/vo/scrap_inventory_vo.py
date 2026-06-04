from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ScrapInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    scrap_no: str | None = Field(default=None, description='Scrap inventory no')
    scrap_category: str | None = Field(default=None, description='steel_scrap/hardware_scrap')
    material_category: str | None = Field(default=None, description='steel_plate/hardware_standard')
    material_category_label: str | None = Field(default=None, description='Material category label')
    material_id: int | None = Field(default=None, description='Material id')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    material_mark: str | None = Field(default=None, description='Material mark')
    material_keyword: str | None = Field(default=None, description='Material no/name/mark keyword')
    specification: str | None = Field(default=None, description='Specification')
    length: Decimal | None = Field(default=None, description='Length mm')
    width: Decimal | None = Field(default=None, description='Width mm')
    height: Decimal | None = Field(default=None, description='Height mm')
    weight: Decimal | None = Field(default=None, description='Weight kg')
    unit: str | None = Field(default=None, description='Unit')
    quantity: Decimal | None = Field(default=Decimal('0'), description='Total quantity')
    available_quantity: Decimal | None = Field(default=Decimal('0'), description='Available quantity')
    reserved_quantity: Decimal | None = Field(default=Decimal('0'), description='Reserved quantity')
    used_quantity: Decimal | None = Field(default=Decimal('0'), description='Used quantity')
    source_batch_id: int | None = Field(default=None, description='Source material batch id')
    source_batch_no: str | None = Field(default=None, description='Source material batch no')
    source_inbound_detail_id: int | None = Field(default=None, description='Source inbound detail id')
    warehouse: str | None = Field(default=None, description='Warehouse')
    location: str | None = Field(default=None, description='Location')
    status: str | None = Field(default='available', description='Status')
    remark: str | None = Field(default=None, description='Remark')
    created_by: int | None = Field(default=None, description='Created by')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_by: int | None = Field(default=None, description='Updated by')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class ScrapInventoryQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    scrap_no: str | None = Field(default=None, description='Scrap inventory no')
    scrap_category: str | None = Field(default=None, description='steel_scrap/hardware_scrap')
    material_category: str | None = Field(default=None, description='steel_plate/hardware_standard')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    material_mark: str | None = Field(default=None, description='Material mark')
    material_keyword: str | None = Field(default=None, description='Material no/name/mark keyword')
    specification: str | None = Field(default=None, description='Specification')
    warehouse: str | None = Field(default=None, description='Warehouse')
    status: str | None = Field(default=None, description='Status')
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class ScrapInventoryTransferModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_batch_id: int = Field(description='Source material batch id')
    transfer_quantity: Decimal = Field(description='Transfer quantity')
    warehouse: str | None = Field(default=None, description='Target warehouse')
    location: str | None = Field(default=None, description='Target location')
    remark: str | None = Field(default=None, description='Transfer remark')


class ScrapInventorySaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    scrap_category: str | None = Field(default=None, description='steel_scrap/hardware_scrap')
    material_category: str | None = Field(default=None, description='steel_plate/hardware_standard')
    material_id: int | None = Field(default=None, description='Material id')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str = Field(description='Material name')
    material_mark: str | None = Field(default=None, description='Material mark')
    specification: str | None = Field(default=None, description='Specification')
    length: Decimal | None = Field(default=None, description='Length mm')
    width: Decimal | None = Field(default=None, description='Width mm')
    height: Decimal | None = Field(default=None, description='Height mm')
    weight: Decimal | None = Field(default=None, description='Weight kg')
    unit: str | None = Field(default=None, description='Unit')
    quantity: Decimal = Field(default=Decimal('0'), description='Total quantity')
    available_quantity: Decimal | None = Field(default=None, description='Available quantity')
    reserved_quantity: Decimal | None = Field(default=None, description='Reserved quantity')
    used_quantity: Decimal | None = Field(default=None, description='Used quantity')
    source_batch_id: int | None = Field(default=None, description='Source material batch id')
    source_batch_no: str | None = Field(default=None, description='Source material batch no')
    source_inbound_detail_id: int | None = Field(default=None, description='Source inbound detail id')
    warehouse: str | None = Field(default=None, description='Warehouse')
    location: str | None = Field(default=None, description='Location')
    status: str | None = Field(default='available', description='Status')
    remark: str | None = Field(default=None, description='Remark')


class DeleteScrapInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='IDs')


class ScrapInventoryFlowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    scrap_inventory_id: int | None = Field(default=None, description='Scrap inventory id')
    flow_type: str | None = Field(default=None, description='Flow type')
    quantity: Decimal | None = Field(default=Decimal('0'), description='Flow quantity')
    before_quantity: Decimal | None = Field(default=Decimal('0'), description='Before available quantity')
    after_quantity: Decimal | None = Field(default=Decimal('0'), description='After available quantity')
    business_type: str | None = Field(default=None, description='Business type')
    business_id: int | None = Field(default=None, description='Business id')
    remark: str | None = Field(default=None, description='Remark')
    created_by: int | None = Field(default=None, description='Created by')
    created_at: datetime | None = Field(default=None, description='Created at')


class ScrapInventoryFlowQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    scrap_inventory_id: int | None = Field(default=None, description='Scrap inventory id')
    business_type: str | None = Field(default=None, description='Business type')
    business_id: int | None = Field(default=None, description='Business id')
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')
