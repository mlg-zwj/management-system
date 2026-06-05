from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class EntrustArrivalConfirmPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1)
    shipment_no: Optional[str] = None
    order_no: Optional[str] = None
    supplier_id: Optional[int] = None
    arrival_status: Optional[str] = None


class EntrustArrivalConfirmRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    shipment_no: str
    order_no: Optional[str] = None
    order_id: Optional[int] = None
    supplier_name: Optional[str] = None
    outsource_type: Optional[str] = None
    outsource_type_label: Optional[str] = None
    delivery_qty: int = 0
    arrival_confirmed_qty: int = 0
    arrival_exception_qty: int = 0
    pending_arrival_qty: int = 0
    pending_inbound_qty: int = 0
    inbound_received_qty: int = 0
    return_qty: int = 0
    logistics_no: Optional[str] = None
    delivery_time: Optional[datetime] = None
    arrival_status: Optional[str] = None
    arrival_status_label: Optional[str] = None


class EntrustArrivalConfirmDetailItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    order_no: Optional[str] = None
    mold_no: Optional[str] = None
    part_no: Optional[str] = None
    part_name: Optional[str] = None
    is_end_operation: Optional[bool] = None
    is_end_operation_label: Optional[str] = None
    target_warehouse: Optional[str] = None
    delivery_qty: int = 0
    arrival_confirmed_qty: int = 0
    arrival_exception_qty: int = 0
    pending_arrival_qty: int = 0
    inbound_received_qty: int = 0
    return_qty: int = 0
    pending_inbound_qty: int = 0


class EntrustArrivalConfirmDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    shipment_no: str
    order_no: Optional[str] = None
    order_id: Optional[int] = None
    supplier_name: Optional[str] = None
    outsource_type: Optional[str] = None
    outsource_type_label: Optional[str] = None
    logistics_no: Optional[str] = None
    delivery_time: Optional[datetime] = None
    delivery_qty: int = 0
    arrival_confirmed_qty: int = 0
    arrival_exception_qty: int = 0
    pending_arrival_qty: int = 0
    pending_inbound_qty: int = 0
    inbound_received_qty: int = 0
    return_qty: int = 0
    arrival_status: Optional[str] = None
    arrival_status_label: Optional[str] = None
    details: list[EntrustArrivalConfirmDetailItemModel] = Field(default_factory=list)


class EntrustArrivalConfirmSubmitItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    shipment_line_id: int
    confirmed_arrival_qty: int = Field(default=0, ge=0)
    missing_qty: int = Field(default=0, ge=0)
    damaged_qty: int = Field(default=0, ge=0)
    remark: Optional[str] = None


class EntrustArrivalConfirmSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: Optional[str] = None
    confirm_details: list[EntrustArrivalConfirmSubmitItemModel] = Field(min_length=1)


class EntrustArrivalConfirmSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    shipment_id: int
    arrival_status: str
    confirmed_at: datetime


class EntrustInboundConfirmItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    shipment_line_id: int
    inbound_qty: int = Field(default=0, ge=0)


class EntrustInboundConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: Optional[str] = None
    inbound_details: list[EntrustInboundConfirmItemModel] = Field(min_length=1)


class EntrustInboundConfirmResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    shipment_id: int
    inbound_count: int = 0
    confirmed_at: datetime
