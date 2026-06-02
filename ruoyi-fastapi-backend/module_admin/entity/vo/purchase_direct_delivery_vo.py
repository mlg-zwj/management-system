from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseDirectDeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    delivery_no: str | None = Field(default=None, description='Direct delivery no')
    source_type: str | None = Field(default='purchase_order_detail', description='Source type')
    purchase_order_id: int | None = Field(default=None, description='Purchase order ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    purchase_order_detail_id: int | None = Field(default=None, description='Purchase order detail ID')
    material_supplier_id: int | None = Field(default=None, description='Material supplier ID')
    material_supplier_name: str | None = Field(default=None, description='Material supplier name')
    outsource_processor_id: int | None = Field(default=None, description='Outsource processor ID')
    outsource_processor_name: str | None = Field(default=None, description='Outsource processor name')
    receive_site_id: int | None = Field(default=None, description='Receive site ID')
    receive_site_name: str | None = Field(default=None, description='Receive site name')
    receive_site_type: str | None = Field(default=None, description='Receive site type')
    external_order_no: str | None = Field(default=None, description='External EO order no')
    external_receiver_name: str | None = Field(default=None, description='External receiver name')
    external_receiver_address: str | None = Field(default=None, description='External receiver address')
    import_source: str | None = Field(default=None, description='Compatible import source')
    warehouse_id: int | None = Field(default=None, description='Warehouse ID for material stock source')
    stock_batch_id: int | None = Field(default=None, description='Stock batch ID for material stock source')
    inventory_item_id: int | None = Field(default=None, description='Inventory item ID for material stock source')
    real_outbound_id: int | None = Field(default=None, description='Real outbound order ID for material stock source')
    real_outbound_detail_id: int | None = Field(default=None, description='Real outbound detail ID for material stock source')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_id: int | None = Field(default=None, description='Part ID')
    part_name: str | None = Field(default=None, description='Part name')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    delivery_qty: float | None = Field(default=None, description='Delivered quantity')
    processor_confirmed_qty: float | None = Field(default=None, description='Processor confirmed quantity')
    company_confirmed_qty: float | None = Field(default=None, description='Company confirmed quantity')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    supplier_delivery_time: datetime | None = Field(default=None, description='Supplier delivery time')
    processor_confirm_time: datetime | None = Field(default=None, description='Processor confirm time')
    company_confirm_time: datetime | None = Field(default=None, description='Company confirm time')
    settlement_basis_flag: int | None = Field(default=None, description='Settlement basis flag')
    exception_flag: int | None = Field(default=None, description='Exception flag')
    exception_remark: str | None = Field(default=None, description='Exception remark')
    virtual_inbound_id: int | None = Field(default=None, description='Virtual inbound ID')
    virtual_outbound_id: int | None = Field(default=None, description='Virtual outbound ID')
    inbound_unit_price: float | None = Field(default=None, description='Virtual inbound unit price')
    outbound_unit_price: float | None = Field(default=None, description='Virtual outbound unit price')
    inbound_amount: float | None = Field(default=None, description='Virtual inbound amount')
    outbound_amount: float | None = Field(default=None, description='Virtual outbound amount')
    price_diff_amount: float | None = Field(default=None, description='Virtual price diff amount')
    status: str | None = Field(default=None, description='shipping/processor_confirmed/company_confirmed/cancelled')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')


class PurchaseDirectDeliveryQueryModel(PurchaseDirectDeliveryModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class PurchaseDirectDeliveryPageQueryModel(PurchaseDirectDeliveryQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class PurchaseDirectDeliveryConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    confirm_qty: float | None = Field(default=None, description='Confirmed quantity')
    exception_flag: int | None = Field(default=0, description='Exception flag')
    exception_remark: str | None = Field(default=None, description='Exception remark')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseDirectDeliveryShipModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    delivery_qty: float | None = Field(default=None, description='Delivered quantity')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseDirectDeliveryVirtualOutboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    outbound_unit_price: float | None = Field(default=None, description='Virtual outbound unit price')
    remark: str | None = Field(default=None, description='Remark')


class DeletePurchaseDirectDeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='IDs to delete')
