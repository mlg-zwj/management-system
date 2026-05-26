from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PurchaseDeliveryPlanModel(BaseModel):
    model_config = ConfigDict(alias_generator=None, populate_by_name=True, from_attributes=True)

    id: int | None = Field(default=None)
    plan_no: str | None = Field(default=None)
    purchase_order_id: int | None = Field(default=None)
    purchase_order_no: str | None = Field(default=None)
    purchase_order_detail_id: int | None = Field(default=None)
    supplier_id: int | None = Field(default=None)
    supplier_name: str | None = Field(default=None)
    material_id: int | None = Field(default=None)
    material_no: str | None = Field(default=None)
    material_name: str | None = Field(default=None)
    specification: str | None = Field(default=None)
    unit: str | None = Field(default=None)
    mold_id: int | None = Field(default=None)
    mold_no: str | None = Field(default=None)
    part_id: int | None = Field(default=None)
    part_no: str | None = Field(default=None)
    part_name: str | None = Field(default=None)
    planned_quantity: Decimal | None = Field(default=Decimal('0'))
    shipped_quantity: Decimal | None = Field(default=Decimal('0'))
    received_quantity: Decimal | None = Field(default=Decimal('0'))
    confirmed_quantity: Decimal | None = Field(default=Decimal('0'))
    receive_mode: str | None = Field(default='company_warehouse')
    receive_site_id: int | None = Field(default=None)
    receive_site_name: str | None = Field(default=None)
    receive_site_type: str | None = Field(default=None)
    receiver_partner_id: int | None = Field(default=None)
    receiver_partner_name: str | None = Field(default=None)
    address_snapshot: str | None = Field(default=None)
    contact_snapshot: str | None = Field(default=None)
    phone_snapshot: str | None = Field(default=None)
    status: str | None = Field(default='pending_ship')
    source_plan_id: int | None = Field(default=None)
    remark: str | None = Field(default=None)
    created_by: int | None = Field(default=None)
    created_at: datetime | None = Field(default=None)
    updated_by: int | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)


class PurchaseDeliveryPlanPageQueryModel(BaseModel):
    purchase_order_id: int | None = Field(default=None)
    purchase_order_detail_id: int | None = Field(default=None)
    supplier_id: int | None = Field(default=None)
    receiver_partner_id: int | None = Field(default=None)
    receive_mode: str | None = Field(default=None)
    status: str | None = Field(default=None)
    page_num: int = Field(default=1)
    page_size: int = Field(default=10)


class PurchaseDeliveryPlanSplitItemModel(BaseModel):
    planned_quantity: Decimal
    receive_mode: str
    receive_site_id: int | None = None
    receive_site_name: str | None = None
    receive_site_type: str | None = None
    receiver_partner_id: int | None = None
    receiver_partner_name: str | None = None
    address_snapshot: str | None = None
    contact_snapshot: str | None = None
    phone_snapshot: str | None = None
    remark: str | None = None


class PurchaseDeliveryPlanSplitModel(BaseModel):
    purchase_order_detail_id: int
    replace_existing_pending: bool = False
    plans: list[PurchaseDeliveryPlanSplitItemModel]


class PurchaseDeliveryPlanShipModel(BaseModel):
    shipped_quantity: Decimal
    logistics_no: str | None = None
    remark: str | None = None


class OutsourceDeliveryReceiptModel(BaseModel):
    delivery_plan_id: int
    received_quantity: Decimal
    qualified_quantity: Decimal | None = None
    exception_quantity: Decimal | None = None
    receipt_voucher: str | None = None
    exception_remark: str | None = None
    remark: str | None = None


class OutsourceDeliveryCompanyConfirmModel(BaseModel):
    delivery_plan_id: int
    receipt_id: int
    confirmed_quantity: Decimal
    qualified_quantity: Decimal | None = None
    purchase_in_price: Decimal
    outsource_out_price: Decimal
    price_diff_reason: str | None = None
    create_virtual_flows: bool = True
    remark: str | None = None
