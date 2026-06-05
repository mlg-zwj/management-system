from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseDecisionSubmitGroupModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')


class PurchaseDecisionSplitSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_id: int = Field(description='Purchase request ID')
    group_count: int = Field(default=0, description='Created group count')
    groups: list[PurchaseDecisionSubmitGroupModel] = Field(default_factory=list, description='Created groups')


class PurchaseDecisionRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    request_id: int = Field(description='Purchase request ID')
    request_no: str | None = Field(default=None, description='Purchase request no')
    biz_type: str | None = Field(default=None, description='Business type')
    mold_no: str | None = Field(default=None, description='Mold no')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_site_id: int | None = Field(default=None, description='Receive site id')
    receive_site_name: str | None = Field(default=None, description='Receive site name')
    receive_site_type: str | None = Field(default=None, description='Receive site type')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    detail_count: int = Field(default=0, description='Detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')
    delivery_date: datetime | None = Field(default=None, description='Delivery date')
    pricing_mode: str | None = Field(default=None, description='Pricing mode')
    final_confirmed_price: float | None = Field(default=None, description='Final confirmed price')
    group_status: str = Field(description='Group status')
    decision_status_label: str = Field(description='Decision status label')
    current_stage_code: str | None = Field(default=None, description='Unified current stage code')
    abnormal_flag: bool = Field(default=False, description='Whether abnormal')
    abnormal_reason: str | None = Field(default=None, description='Abnormal reason')
    frozen_flag: bool = Field(default=False, description='Whether group is frozen')


class PurchaseDecisionDetailItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_detail_id: int = Field(description='Purchase request detail ID')
    material_no: str | None = Field(default=None, description='Material no')
    material_name: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    material_mark: str | None = Field(default=None, description='Material mark')
    part_name: str | None = Field(default=None, description='Part name')
    group_quantity: float = Field(default=0, description='Grouped quantity')
    weight: float | None = Field(default=None, description='Weight')
    split_weight: float | None = Field(default=None, description='Grouped total weight')
    unit_price: float | None = Field(default=None, description='Decision-stage unit price')
    total_price: float = Field(default=0, description='Decision-stage total price')
    steel_base_unit_price: float | None = Field(default=None, description='Steel base unit price')
    steel_base_amount: float | None = Field(default=None, description='Steel base amount')
    steel_long_fee_rule_id: int | None = Field(default=None, description='Steel long fee rule ID')
    steel_long_fee_price: float | None = Field(default=None, description='Steel long fee price')
    steel_long_fee_amount: float | None = Field(default=None, description='Steel long fee amount')


class PurchaseDecisionGroupCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = Field(default=None, description='Candidate ID')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    rank_no: int | None = Field(default=None, description='Rank number')
    match_score: float | None = Field(default=None, description='Match score')
    price_score: float | None = Field(default=None, description='Price score')
    delivery_score: float | None = Field(default=None, description='Delivery score')
    quality_score: float | None = Field(default=None, description='Quality score')
    cooperation_score: float | None = Field(default=None, description='Cooperation score')
    total_score: float | None = Field(default=None, description='Total score')
    price: float | None = Field(default=None, description='Candidate reference price')
    supplier_priority_no: int | None = Field(default=None, description='Supplier category config priority')
    price_priority_no: int | None = Field(default=None, description='Supplier price priority')
    status: str | None = Field(default=None, description='Candidate status')
    source_type: str | None = Field(default=None, description='Source type')
    match_reason: str | None = Field(default=None, description='Match reason')
    site_priority_level: int | None = Field(default=None, description='Receive site priority level')
    site_priority_type: str | None = Field(default=None, description='Receive site priority type')
    ranking_reason: str | None = Field(default=None, description='Ranking reason')


class PurchaseDecisionDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    request_id: int = Field(description='Purchase request ID')
    request_no: str | None = Field(default=None, description='Purchase request no')
    biz_type: str | None = Field(default=None, description='Business type')
    supplier_id: int | None = Field(default=None, description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    mold_no: str | None = Field(default=None, description='Mold no')
    receive_mode: str | None = Field(default='company_warehouse', description='Receive mode')
    receive_site_id: int | None = Field(default=None, description='Receive site id')
    receive_site_name: str | None = Field(default=None, description='Receive site name')
    receive_site_type: str | None = Field(default=None, description='Receive site type')
    receive_address_snapshot: str | None = Field(default=None, description='Receive address snapshot')
    detail_count: int = Field(default=0, description='Detail count')
    total_quantity: float = Field(default=0, description='Total quantity')
    total_amount: float = Field(default=0, description='Total amount')
    delivery_date: datetime | None = Field(default=None, description='Delivery date')
    pricing_mode: str | None = Field(default=None, description='Pricing mode')
    suggested_price: float | None = Field(default=None, description='Suggested price')
    final_confirmed_price: float | None = Field(default=None, description='Final confirmed price')
    pricing_remark: str | None = Field(default=None, description='Pricing remark')
    group_status: str = Field(description='Group status')
    decision_status_label: str = Field(description='Decision status label')
    current_stage_code: str | None = Field(default=None, description='Unified current stage code')
    abnormal_flag: bool = Field(default=False, description='Whether abnormal')
    abnormal_reason: str | None = Field(default=None, description='Abnormal reason')
    frozen_flag: bool = Field(default=False, description='Whether group is frozen')
    order_no: str | None = Field(default=None, description='Generated order no')
    details: list[PurchaseDecisionDetailItemModel] = Field(default_factory=list, description='Grouped details')
    candidates: list[PurchaseDecisionGroupCandidateModel] = Field(default_factory=list, description='Group supplier candidates')


class PurchaseDecisionConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int | None = Field(default=None, description='Confirmed supplier ID')
    delivery_date: datetime = Field(description='Delivery date')
    pricing_mode: str = Field(description='Pricing mode')
    suggested_price: float | None = Field(default=None, description='Suggested price')
    final_confirmed_price: float = Field(description='Final confirmed price')
    pricing_remark: str | None = Field(default=None, description='Pricing remark')


class PurchaseDecisionHardwareQuoteLineModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_detail_id: int = Field(description='Purchase request detail ID')
    unit_price: float = Field(description='Quoted unit price')


class PurchaseDecisionHardwareQuoteSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='Quoted supplier ID')
    remark: str | None = Field(default=None, description='Quote remark')
    lines: list[PurchaseDecisionHardwareQuoteLineModel] = Field(default_factory=list, description='Quote lines')


class PurchaseDecisionHardwareQuoteSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    approval_count: int = Field(default=0, description='Created approval count')
    approval_ids: list[int] = Field(default_factory=list, description='Created approval IDs')


class PurchaseDecisionSupplierInquirySendModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='Target supplier ID')


class PurchaseDecisionSupplierInquirySendResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    supplier_id: int = Field(description='Target supplier ID')
    inquiry_id: int = Field(description='Created or reused inquiry ID')
    invitation_id: int = Field(description='Created or reused invitation ID')
    status: str = Field(description='Invitation status')
    reused: bool = Field(default=False, description='Whether reused an existing invitation')


class PurchaseDecisionConfirmResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    group_status: str = Field(description='Group status')
    decision_confirmed_at: datetime | None = Field(default=None, description='Decision confirmed at')
