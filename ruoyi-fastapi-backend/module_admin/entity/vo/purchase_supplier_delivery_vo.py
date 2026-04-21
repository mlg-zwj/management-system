from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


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
    received_qty: float | None = Field(default=None, description='Received quantity')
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
    part_no: str | None = Field(default=None, description='Part no')
    delivery_qty: float | None = Field(default=None, description='Delivery quantity')
    received_qty: float | None = Field(default=None, description='Received quantity')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')
    status: str | None = Field(default=None, description='shipping/partial_received/received/cancelled')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
    detail_list: list[PurchaseSupplierDeliveryDetailModel] | None = Field(default=None, description='Detail list')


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
