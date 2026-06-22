from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class SupplierDeliveryAvailableDetailQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='Search keyword')
    order_id: int | None = Field(default=None, description='Purchase order ID')
    destination_key: str | None = Field(default=None, description='Destination key')
    receive_mode: str | None = Field(default=None, description='Receive mode')
    receive_site_id: int | None = Field(default=None, description='Receive site ID')
    limit: int = Field(default=500, description='Result limit')


class SupplierDeliveryAvailableDestinationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    destination_key: str = Field(description='Destination key')
    receive_mode: str = Field(description='Receive mode')
    receive_site_id: int | None = Field(default=None, description='Receive site ID')
    receive_site_name: str | None = Field(default=None, description='Receive site name')
    receive_site_type: str | None = Field(default=None, description='Receive site type')
    receiver_partner_id: int | None = Field(default=None, description='Receiver partner ID')
    receiver_partner_name: str | None = Field(default=None, description='Receiver partner name')
    receiver_address: str | None = Field(default=None, description='Receiver address')
    available_detail_count: int = Field(default=0, description='Available detail count')
    available_quantity: float = Field(default=0, description='Available quantity')


class SupplierDeliveryAvailableDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Purchase order ID')
    order_no: str | None = Field(default=None, description='Purchase order no')
    order_detail_id: int = Field(description='Purchase order detail ID')
    source_direct_delivery_id: int | None = Field(default=None, description='Source direct delivery ID')
    receive_mode: str | None = Field(default=None, description='Receive mode')
    receive_site_id: int | None = Field(default=None, description='Receive site ID')
    receive_site_name: str | None = Field(default=None, description='Receive site name')
    receive_site_type: str | None = Field(default=None, description='Receive site type')
    receiver_partner_id: int | None = Field(default=None, description='Receiver partner ID')
    receiver_partner_name: str | None = Field(default=None, description='Receiver partner name')
    receiver_address: str | None = Field(default=None, description='Receiver address')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    material_mark: str | None = Field(default=None, description='Material mark')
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
    material_mark: str | None = Field(default=None, description='Material mark')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    delivery_qty: float | None = Field(default=None, description='Delivery quantity')
    receive_mode: str | None = Field(default=None, description='Receive mode snapshot')
    receive_site_id: int | None = Field(default=None, description='Receive site ID snapshot')
    source_direct_delivery_id: int | None = Field(default=None, description='Source direct delivery ID')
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
    qr_token: str | None = Field(default=None, description='Delivery QR token')
    qr_version: int | None = Field(default=None, description='Delivery QR version')
    qr_code_url: str | None = Field(default=None, description='Delivery QR scan URL')
    qr_generated_at: datetime | None = Field(default=None, description='Delivery QR generated at')
    receive_mode: str | None = Field(default=None, description='Receive mode snapshot')
    receive_site_id: int | None = Field(default=None, description='Receive site ID snapshot')
    receive_site_name: str | None = Field(default=None, description='Receive site name snapshot')
    receive_site_type: str | None = Field(default=None, description='Receive site type snapshot')
    receiver_partner_id: int | None = Field(default=None, description='Receiver partner ID snapshot')
    receiver_partner_name: str | None = Field(default=None, description='Receiver partner name snapshot')
    receiver_address: str | None = Field(default=None, description='Receiver address snapshot')
    source_direct_delivery_id: int | None = Field(default=None, description='Source direct delivery ID')
    status: str | None = Field(default=None, description='shipping/partial_received/received/cancelled')
    arrival_status: str | None = Field(default=None, description='Arrival status')
    modify_confirm_status: str | None = Field(default=None, description='Modify confirm status')
    pending_modify_request_id: int | None = Field(default=None, description='Pending modify request ID')
    pending_modify_summary: str | None = Field(default=None, description='Pending modify summary')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
    detail_list: list[PurchaseSupplierDeliveryDetailModel] | None = Field(default=None, description='Detail list')
    exception_list: list['PurchaseSupplierDeliveryExceptionModel'] | None = Field(default=None, description='Exception list')
    latest_modify_request: dict | None = Field(default=None, description='Latest delivery modify request')
    modify_request_list: list[dict] | None = Field(default=None, description='Delivery modify request list')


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


class PurchaseSupplierDeliveryQrResolveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    delivery: PurchaseSupplierDeliveryModel | None = Field(default=None, description='Resolved delivery')
    valid: bool = Field(default=False, description='Whether QR points to the current valid delivery version')
    reason: str | None = Field(default=None, description='Invalid reason')


class PurchaseSupplierDeliveryUpdateDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Delivery detail ID')
    delivery_qty: float = Field(description='Delivery quantity')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseSupplierDeliveryUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    logistics_no: str | None = Field(default=None, description='Logistics no')
    delivery_time: datetime | None = Field(default=None, description='Delivery time')
    expected_arrival_time: datetime | None = Field(default=None, description='Expected arrival time')
    receive_site_id: int | None = Field(default=None, description='Receive site ID snapshot')
    receive_site_name: str | None = Field(default=None, description='Receive site name snapshot')
    receive_site_type: str | None = Field(default=None, description='Receive site type snapshot')
    receiver_partner_id: int | None = Field(default=None, description='Receiver partner ID snapshot')
    receiver_partner_name: str | None = Field(default=None, description='Receiver partner name snapshot')
    receiver_address: str | None = Field(default=None, description='Receiver address snapshot')
    remark: str | None = Field(default=None, description='Remark')
    change_reason: str | None = Field(default=None, description='Change reason')
    detail_list: list[PurchaseSupplierDeliveryUpdateDetailModel] = Field(default_factory=list, description='Detail list')


class PurchaseSupplierDeliveryModifyRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    request_no: str | None = Field(default=None, description='Request no')
    delivery_id: int | None = Field(default=None, description='Delivery ID')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    partner_id: int | None = Field(default=None, description='Supplier partner ID')
    partner_name: str | None = Field(default=None, description='Supplier partner name')
    before_payload: str | None = Field(default=None, description='Before payload JSON')
    after_payload: str | None = Field(default=None, description='After payload JSON')
    before_data: dict | None = Field(default=None, description='Before payload object')
    after_data: dict | None = Field(default=None, description='After payload object')
    change_reason: str | None = Field(default=None, description='Change reason')
    status: str | None = Field(default=None, description='pending/confirmed/rejected/closed')
    supplier_remark: str | None = Field(default=None, description='Supplier remark')
    exception_id: int | None = Field(default=None, description='Related exception ID')
    requested_by: int | None = Field(default=None, description='Requested by')
    requested_by_name: str | None = Field(default=None, description='Requested by name')
    requested_at: datetime | None = Field(default=None, description='Requested at')
    confirmed_by: int | None = Field(default=None, description='Confirmed by')
    confirmed_by_name: str | None = Field(default=None, description='Confirmed by name')
    confirmed_at: datetime | None = Field(default=None, description='Confirmed at')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')


class PurchaseSupplierDeliveryModifySubmitModel(PurchaseSupplierDeliveryUpdateModel):
    change_reason: str = Field(description='Change reason')


class PurchaseSupplierDeliveryModifyActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_remark: str | None = Field(default=None, description='Supplier remark')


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


class SupplierExceptionSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Purchase order ID')
    order_detail_id: int | None = Field(default=None, description='Purchase order detail ID')
    exception_type: str = Field(default='delay', description='Exception type')
    reason: str = Field(description='Exception reason')
    affected_qty: float | None = Field(default=None, description='Affected quantity')
    requested_delivery_date: datetime | None = Field(default=None, description='Requested delivery date')
    remark: str | None = Field(default=None, description='Remark')
    attachments: list[dict] = Field(default_factory=list, description='Attachments')


class SupplierMoldQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str = Field(description='Mold no')
    page_size: int = Field(default=50, description='Page size')


class PurchaseSupplierDeliveryQueryModel(PurchaseSupplierDeliveryModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')
    only_modifiable: bool | None = Field(default=None, description='Only modifiable deliveries')
    exclude_pending_modify: bool | None = Field(default=None, description='Exclude pending modify deliveries')


class PurchaseSupplierDeliveryPageQueryModel(PurchaseSupplierDeliveryQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class SupplierOrderConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    promised_delivery_date: datetime | None = Field(default=None, description='Supplier promised delivery date')
    remark: str | None = Field(default=None, description='Remark')


class SupplierQuoteTaskQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str | None = Field(default=None, description='Mold no')
    status: str | None = Field(default=None, description='Quote task status')
    begin_time: str | None = Field(default=None, description='Begin deadline time')
    end_time: str | None = Field(default=None, description='End deadline time')
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class SupplierQuoteSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    unit_price: float | None = Field(default=None, description='Unit price')
    total_price: float | None = Field(default=None, description='Total price')
    line_prices: list[dict] = Field(default_factory=list, description='Line prices')
    delivery_date: datetime = Field(description='Supplier available delivery date')
    remark: str | None = Field(default=None, description='Remark')
    attachments: list[dict] = Field(default_factory=list, description='Attachments')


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
