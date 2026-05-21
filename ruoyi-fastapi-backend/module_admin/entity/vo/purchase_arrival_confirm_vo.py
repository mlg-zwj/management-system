from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseArrivalConfirmSubmitDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    delivery_detail_id: int = Field(description='Delivery detail ID')
    confirmed_arrival_qty: float = Field(default=0, description='Confirmed arrival quantity')
    missing_qty: float = Field(default=0, description='Missing quantity')
    damaged_qty: float = Field(default=0, description='Damaged quantity')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseArrivalConfirmSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: str | None = Field(default=None, description='Arrival remark')
    confirm_details: list[PurchaseArrivalConfirmSubmitDetailModel] = Field(default_factory=list, description='Arrival confirm details')


class PurchaseArrivalConfirmSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    delivery_id: int = Field(description='Delivery ID')
    arrival_confirm_no: str = Field(description='Arrival confirm no')
    arrival_status: str = Field(description='Arrival status')
    confirmed_at: datetime | None = Field(default=None, description='Confirmed at')


class PurchaseArrivalConfirmRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Delivery ID')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    partner_name: str | None = Field(default=None, description='Supplier name')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')
    delivery_qty: float = Field(default=0, description='Delivery quantity')
    arrival_confirmed_qty: float = Field(default=0, description='Arrival confirmed quantity')
    arrival_exception_qty: float = Field(default=0, description='Arrival exception quantity')
    pending_arrival_qty: float = Field(default=0, description='Pending arrival quantity')
    received_qty: float = Field(default=0, description='Inbound received quantity')
    return_qty: float = Field(default=0, description='Return quantity')
    pending_inbound_qty: float = Field(default=0, description='Pending inbound quantity')
    arrival_status: str = Field(description='Arrival status')
    arrival_status_label: str = Field(description='Arrival status label')


class PurchaseArrivalConfirmDetailItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Delivery detail ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    material_name: str | None = Field(default=None, description='Material name')
    material_no: str | None = Field(default=None, description='Material no')
    specification: str | None = Field(default=None, description='Specification')
    delivery_qty: float = Field(default=0, description='Delivery quantity')
    arrival_confirmed_qty: float = Field(default=0, description='Arrival confirmed quantity')
    arrival_exception_qty: float = Field(default=0, description='Arrival exception quantity')
    pending_arrival_qty: float = Field(default=0, description='Pending arrival quantity')
    received_qty: float = Field(default=0, description='Inbound received quantity')
    return_qty: float = Field(default=0, description='Returned quantity')
    pending_inbound_qty: float = Field(default=0, description='Pending inbound quantity')


class PurchaseArrivalConfirmDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Delivery ID')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    partner_name: str | None = Field(default=None, description='Supplier name')
    logistics_no: str | None = Field(default=None, description='Logistics no')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')
    delivery_qty: float = Field(default=0, description='Delivery quantity')
    arrival_confirmed_qty: float = Field(default=0, description='Arrival confirmed quantity')
    arrival_exception_qty: float = Field(default=0, description='Arrival exception quantity')
    pending_arrival_qty: float = Field(default=0, description='Pending arrival quantity')
    pending_inbound_qty: float = Field(default=0, description='Pending inbound quantity')
    received_qty: float = Field(default=0, description='Inbound received quantity')
    return_qty: float = Field(default=0, description='Returned quantity')
    arrival_status: str = Field(description='Arrival status')
    arrival_status_label: str = Field(description='Arrival status label')
    exception_count: int = Field(default=0, description='Exception count')
    details: list[PurchaseArrivalConfirmDetailItemModel] = Field(default_factory=list, description='Delivery details')


class PurchaseArrivalConfirmPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    purchase_order_id: int | None = Field(default=None, description='Purchase order ID')
    purchase_order_no: str | None = Field(default=None, description='Purchase order no')
    partner_id: int | None = Field(default=None, description='Partner ID')
    arrival_status: str | None = Field(default=None, description='Arrival status')
