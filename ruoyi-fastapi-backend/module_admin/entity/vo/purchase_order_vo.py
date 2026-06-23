from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel


class PurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    order_no: str | None = Field(default=None, description='Order no')
    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_no: str | None = Field(default=None, description='Purchase request no')
    contract_id: int | None = Field(default=None, description='Contract ID')
    contract_no: str | None = Field(default=None, description='Contract no')
    project_id: int | None = Field(default=None, description='Project ID')
    project_no: str | None = Field(default=None, description='Project no')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_party_type: str | None = Field(default='company', description='Receive party type')
    receive_party_id: int | None = Field(default=None, description='Receive party ID')
    receive_party_name: str | None = Field(default=None, description='Receive party name')
    contact_person: str | None = Field(default=None, description='Contact person')
    contact_phone: str | None = Field(default=None, description='Contact phone')
    total_amount: float | None = Field(default=None, description='Total amount')
    status: int | None = Field(default=None, description='Status')
    supplier_confirm_status: int | None = Field(default=None, description='Supplier confirm status')
    supplier_confirm_time: datetime | None = Field(default=None, description='Supplier confirm time')
    supplier_promised_delivery_date: datetime | None = Field(default=None, description='Supplier promised delivery date')
    supplier_confirm_user_id: int | None = Field(default=None, description='Supplier confirm user ID')
    supplier_confirm_user_name: str | None = Field(default=None, description='Supplier confirm user name')
    supplier_confirm_remark: str | None = Field(default=None, description='Supplier confirm remark')
    order_date: datetime | None = Field(default=None, description='Order date')
    expected_date: datetime | None = Field(default=None, description='Expected arrival date')
    payment_status: int | None = Field(default=None, description='Payment status')
    payment_amount: float | None = Field(default=None, description='Payment amount')
    buyer_id: int | None = Field(default=None, description='Buyer ID')
    buyer_name: str | None = Field(default=None, description='Buyer name')
    buyer_phone: str | None = Field(default=None, description='Buyer phone')
    exclude_order_ids: list[int] = Field(default_factory=list, description='Excluded order IDs for remaining quantity calc')
    latest_expected_date: datetime | None = Field(default=None, description='Latest expected date')
    delay_flag: int | None = Field(default=None, description='Delay flag')
    current_stage_code: str | None = Field(default=None, description='Current procurement stage code')
    current_stage_label: str | None = Field(default=None, description='Current procurement stage label')
    ordered_quantity: float | None = Field(default=0, description='Ordered quantity')
    delivery_quantity: float | None = Field(default=0, description='Delivery quantity')
    arrival_confirmed_quantity: float | None = Field(default=0, description='Arrival confirmed quantity')
    inbound_quantity: float | None = Field(default=0, description='Inbound quantity')
    supplier_return_quantity: float | None = Field(default=0, description='Supplier returned quantity')
    factory_delivery_quantity: float | None = Field(default=0, description='Company warehouse delivery quantity')
    factory_arrival_quantity: float | None = Field(default=0, description='Company warehouse arrival quantity')
    factory_inbound_quantity: float | None = Field(default=0, description='Company warehouse inbound quantity')
    outsource_delivery_quantity: float | None = Field(default=0, description='Direct-to-outsource delivery quantity')
    outsource_processor_quantity: float | None = Field(default=0, description='Outsource processor confirmed quantity')
    outsource_company_quantity: float | None = Field(default=0, description='Company confirmed outsource quantity')
    pending_delivery_quantity: float | None = Field(default=0, description='Pending delivery quantity')
    pending_arrival_quantity: float | None = Field(default=0, description='Pending arrival quantity')
    pending_inbound_quantity: float | None = Field(default=0, description='Pending inbound quantity')
    execution_progress_percent: int | None = Field(default=0, description='Execution progress percent')
    remaining_days: int | None = Field(default=None, description='Remaining days to delivery deadline')
    delivery_risk_status: str | None = Field(default=None, description='Delivery risk status')
    delivery_risk_label: str | None = Field(default=None, description='Delivery risk label')
    reject_transfer_task_id: int | None = Field(default=None, description='Reject transfer task ID')
    reject_transfer_status: str | None = Field(default=None, description='Reject transfer status')
    reject_transfer_target_order_id: int | None = Field(default=None, description='Reject transfer target order ID')
    reject_transfer_target_order_no: str | None = Field(default=None, description='Reject transfer target order no')
    has_open_reject_transfer_task: bool | None = Field(default=False, description='Has open reject transfer task')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Is deleted')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')
    detail_list: list[PurchaseOrderDetailModel] | None = Field(default=None, description='Detail list')


class PurchaseOrderQueryModel(PurchaseOrderModel):
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class PurchaseOrderPageQueryModel(PurchaseOrderQueryModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')


class DeletePurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='IDs')


class PurchaseOrderSplitRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_ids: list[int] = Field(default_factory=list, description='Purchase request IDs')
    request_detail_ids: list[int] = Field(default_factory=list, description='Purchase request detail IDs')
    split_mode: str | None = Field(default='auto_split', description='Split mode')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_party_type: str | None = Field(default='company', description='Receive party type')
    receive_party_id: int | None = Field(default=None, description='Receive party ID')
    receive_party_name: str | None = Field(default=None, description='Receive party name')
    expected_date: datetime | None = Field(default=None, description='Expected date')
    buyer_id: int | None = Field(default=None, description='Buyer ID')
    buyer_name: str | None = Field(default=None, description='Buyer name')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseOrderSplitDetailPreviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_detail_id: int = Field(description='Purchase request detail ID')
    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_no: str | None = Field(default=None, description='Purchase request no')
    supplier_id: int | None = Field(default=None, description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    material_id: int | None = Field(default=None, description='Material ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    unit: str | None = Field(default=None, description='Unit')
    part_id: int | None = Field(default=None, description='Part ID')
    part_name: str | None = Field(default=None, description='Part name')
    quantity: float = Field(default=0, description='Quantity')
    ordered_quantity: float = Field(default=0, description='Ordered quantity')
    remaining_quantity: float = Field(default=0, description='Remaining quantity')
    unit_price: float | None = Field(default=None, description='Unit price')
    total_price: float = Field(default=0, description='Total price')


class PurchaseOrderSplitGroupPreviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    mold_id: int = Field(description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_party_type: str | None = Field(default='company', description='Receive party type')
    receive_party_id: int | None = Field(default=None, description='Receive party ID')
    receive_party_name: str | None = Field(default=None, description='Receive party name')
    request_ids: list[int] = Field(default_factory=list, description='Purchase request IDs')
    request_nos: list[str] = Field(default_factory=list, description='Purchase request nos')
    detail_count: int = Field(default=0, description='Detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')
    details: list[PurchaseOrderSplitDetailPreviewModel] = Field(default_factory=list, description='Details')


class PurchaseOrderSplitPreviewResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_count: int = Field(default=0, description='Group count')
    total_detail_count: int = Field(default=0, description='Total detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')
    groups: list[PurchaseOrderSplitGroupPreviewModel] = Field(default_factory=list, description='Groups')


class PurchaseOrderBatchCreateItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Order ID')
    order_no: str = Field(description='Order no')
    supplier_id: int = Field(description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    mold_id: int | None = Field(default=None, description='Mold ID')
    mold_no: str | None = Field(default=None, description='Mold no')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_party_type: str | None = Field(default='company', description='Receive party type')
    receive_party_id: int | None = Field(default=None, description='Receive party ID')
    receive_party_name: str | None = Field(default=None, description='Receive party name')
    request_ids: list[int] = Field(default_factory=list, description='Purchase request IDs')
    request_nos: list[str] = Field(default_factory=list, description='Purchase request nos')
    detail_count: int = Field(default=0, description='Detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')


class PurchaseOrderBatchCreateResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_count: int = Field(default=0, description='Order count')
    total_detail_count: int = Field(default=0, description='Total detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')
    orders: list[PurchaseOrderBatchCreateItemModel] = Field(default_factory=list, description='Orders')
