from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseOrderDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    order_id: int | None = Field(default=None, description='Purchase order ID')
    order_no: str | None = Field(default=None, description='Purchase order no')
    request_detail_id: int | None = Field(default=None, description='Purchase request detail ID')
    bom_id: int | None = Field(default=None, description='BOM ID')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    material_mark: str | None = Field(default=None, description='Material mark')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    quantity: float | None = Field(default=None, description='Ordered quantity')
    unit_price: float | None = Field(default=None, description='Unit price')
    total_price: float | None = Field(default=None, description='Total price')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_id: int | None = Field(default=None, description='Part ID')
    part_no: str | None = Field(default=None, description='Part no')
    part_name: str | None = Field(default=None, description='Part name')
    inbound_quantity: float | None = Field(default=None, description='Confirmed inbound quantity')
    received_quantity: float | None = Field(default=None, description='Confirmed inbound quantity')
    warehouse_inbound_quantity: float | None = Field(default=None, description='Confirmed company warehouse inbound quantity')
    direct_delivery_quantity: float | None = Field(default=None, description='Confirmed direct delivery quantity')
    occupied_quantity: float | None = Field(default=None, description='Reserved inbound quantity including pending')
    remaining_quantity: float | None = Field(default=None, description='Remaining available inbound quantity')
    supplier_delivery_quantity: float | None = Field(default=None, description='Supplier shipped quantity')
    arrival_confirmed_quantity: float | None = Field(default=None, description='Arrival confirmed quantity')
    factory_delivery_quantity: float | None = Field(default=None, description='Company warehouse delivery quantity')
    factory_arrival_quantity: float | None = Field(default=None, description='Company warehouse arrival quantity')
    factory_inbound_quantity: float | None = Field(default=None, description='Company warehouse inbound quantity')
    outsource_delivery_quantity: float | None = Field(default=None, description='Direct-to-outsource delivery quantity')
    outsource_processor_quantity: float | None = Field(default=None, description='Outsource processor confirmed quantity')
    outsource_company_quantity: float | None = Field(default=None, description='Company confirmed outsource quantity')
    supplier_return_quantity: float | None = Field(default=None, description='Supplier returned quantity')
    supply_remaining_quantity: float | None = Field(default=None, description='Remaining quantity to supply')
    status: int | None = Field(default=None, description='Status')
    supplier_progress_percent: float | None = Field(default=None, description='Supplier progress percent')
    supplier_est_finish_time: datetime | None = Field(default=None, description='Supplier estimated finish time')
    latest_expected_date: datetime | None = Field(default=None, description='Latest expected arrival date')
    delay_flag: int | None = Field(default=None, description='Delay flag')
    delay_reason: str | None = Field(default=None, description='Delay reason')
    drawing_status: str | None = Field(default=None, description='Drawing status')
    drawing_status_label: str | None = Field(default=None, description='Drawing status label')
    drawing_source: str | None = Field(default=None, description='Drawing source')
    drawing_preview_url: str | None = Field(default=None, description='Drawing preview url')
    drawing_download_url: str | None = Field(default=None, description='Drawing download url')
    drawing_file_name: str | None = Field(default=None, description='Drawing file name')
    design_change_impact_flag: int | None = Field(default=None, description='Design change impact flag')
    design_change_impact_note: str | None = Field(default=None, description='Design change impact note')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class PurchaseOrderDetailQueryModel(PurchaseOrderDetailModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class PurchaseOrderDetailPageQueryModel(PurchaseOrderDetailQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class DeletePurchaseOrderDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='IDs to delete')
