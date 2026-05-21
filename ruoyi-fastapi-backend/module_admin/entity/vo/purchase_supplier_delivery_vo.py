from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class SupplierDeliveryAvailableDetailQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='Search keyword')
    limit: int = Field(default=500, description='Result limit')


class SupplierDeliveryAvailableDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Purchase order ID')
    order_no: str | None = Field(default=None, description='Purchase order no')
    order_detail_id: int = Field(description='Purchase order detail ID')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_id: int | None = Field(default=None, description='Part ID')
    part_no: str | None = Field(default=None, description='Part no')
    part_name: str | None = Field(default=None, description='Part name')
    quantity: float = Field(default=0, description='Ordered quantity')
    delivered_quantity: float = Field(default=0, description='Delivered quantity')
    returned_quantity: float = Field(default=0, description='Returned quantity')
    remaining_quantity: float = Field(default=0, description='Remaining available quantity')
    latest_expected_date: datetime | None = Field(default=None, description='Latest expected arrival date')
    expected_date: datetime | None = Field(default=None, description='Order expected arrival date')


class PurchaseSupplierDeliveryDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    delivery_id: int | None = Field(default=None, description='Delivery ID')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    purchase_order_id: int | None = Field(default=None, description='Purchase order ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    purchase_order_detail_id: int | None = Field(default=None, description='Purchase order detail ID')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    delivery_qty: float | None = Field(default=None, description='Delivery quantity')
    arrival_confirmed_qty: float | None = Field(default=None, description='Arrival confirmed quantity')
    arrival_exception_qty: float | None = Field(default=None, description='Arrival exception quantity')
    received_qty: float | None = Field(default=None, description='Received quantity')
    return_qty: float | None = Field(default=None, description='Returned quantity')
    pending_arrival_qty: float | None = Field(default=None, description='Pending arrival quantity')
    pending_inbound_qty: float | None = Field(default=None, description='Pending inbound quantity')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class PurchaseSupplierDeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    purchase_order_id: int | None = Field(default=None, description='Purchase order ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    partner_id: int | None = Field(default=None, description='Supplier partner ID')
    partner_name: str | None = Field(default=None, description='Supplier partner name')
    mold_no: str | None = Field(default=None, description='Mold no')
    material_no: str | None = Field(default=None, description='Material no')
    part_no: str | None = Field(default=None, description='Part no')
    delivery_qty: float | None = Field(default=None, description='Delivery quantity')
    arrival_confirmed_qty: float | None = Field(default=None, description='Arrival confirmed quantity')
    arrival_exception_qty: float | None = Field(default=None, description='Arrival exception quantity')
    received_qty: float | None = Field(default=None, description='Received quantity')
    return_qty: float | None = Field(default=None, description='Returned quantity')
    pending_inbound_qty: float | None = Field(default=None, description='Pending inbound quantity')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')
    status: str | None = Field(default=None, description='shipping/partial_received/received/cancelled')
    arrival_status: str | None = Field(default=None, description='Arrival status')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
    detail_list: list[PurchaseSupplierDeliveryDetailModel] | None = Field(default=None, description='Detail list')
    exception_list: list['PurchaseSupplierDeliveryExceptionModel'] | None = Field(default=None, description='Exception list')


class PurchaseSupplierDeliveryExceptionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    delivery_id: int | None = Field(default=None, description='Delivery ID')
    delivery_detail_id: int | None = Field(default=None, description='Delivery detail ID')
    purchase_order_id: int | None = Field(default=None, description='Purchase order ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    purchase_order_detail_id: int | None = Field(default=None, description='Purchase order detail ID')
    partner_id: int | None = Field(default=None, description='Supplier partner ID')
    partner_name: str | None = Field(default=None, description='Supplier partner name')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    exception_qty: float | None = Field(default=None, description='Exception quantity')
    exception_type: str | None = Field(default=None, description='Exception type')
    remark: str | None = Field(default=None, description='Remark')
    process_status: str | None = Field(default=None, description='Process status')
    process_remark: str | None = Field(default=None, description='Process remark')
    created_by: int | None = Field(default=None, description='Created by')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_by: int | None = Field(default=None, description='Updated by')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')


class PurchaseSupplierDeliveryProcessDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    delivery_detail_id: int = Field(description='Delivery detail ID')
    inbound_quantity: float = Field(default=0, description='Qualified inbound quantity')
    return_quantity: float = Field(default=0, description='Returned quantity')
    exception_type: str | None = Field(default=None, description='Exception type')
    exception_remark: str | None = Field(default=None, description='Exception remark')


class PurchaseSupplierDeliveryProcessModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    warehouse: str | None = Field(default=None, description='Inbound warehouse')
    inbound_date: datetime | None = Field(default=None, description='Inbound date')
    remark: str | None = Field(default=None, description='Remark')
    detail_list: list[PurchaseSupplierDeliveryProcessDetailModel] = Field(default_factory=list, description='Process details')


class PurchaseSupplierDeliveryExceptionQueryModel(PurchaseSupplierDeliveryExceptionModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class PurchaseSupplierDeliveryExceptionPageQueryModel(PurchaseSupplierDeliveryExceptionQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class PurchaseSupplierDeliveryExceptionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_status: str = Field(description='Process status')
    process_remark: str | None = Field(default=None, description='Process remark')


class PurchaseSupplierDeliveryQueryModel(PurchaseSupplierDeliveryModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class PurchaseSupplierDeliveryPageQueryModel(PurchaseSupplierDeliveryQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class SupplierOrderConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: str | None = Field(default=None, description='Remark')


class SupplierOrderProgressModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_progress_percent: float | None = Field(default=None, description='Supplier progress percent')
    supplier_est_finish_time: datetime | None = Field(default=None, description='Supplier estimated finish time')
    latest_expected_date: datetime | None = Field(default=None, description='Latest expected arrival date')
    delay_reason: str | None = Field(default=None, description='Delay reason')
    remark: str | None = Field(default=None, description='Remark')


class DeletePurchaseSupplierDeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='IDs to delete')


PurchaseSupplierDeliveryModel.model_rebuild()
