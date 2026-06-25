from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseDecisionSubmitGroupModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')


class PurchaseDecisionAutoRouteResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str | None = Field(default=None, description='Split group no')
    strategy: str = Field(description='Auto route strategy')
    status: str = Field(description='Auto route status')
    message: str | None = Field(default=None, description='Auto route message')
    dispatch_ids: list[int] = Field(default_factory=list, description='Created dispatch IDs')
    dispatch_id: int | None = Field(default=None, description='Created dispatch ID')
    order_id: int | None = Field(default=None, description='Created or reused purchase order ID')
    order_no: str | None = Field(default=None, description='Created or reused purchase order no')


class PurchaseDecisionSplitSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_id: int = Field(description='Purchase request ID')
    group_count: int = Field(default=0, description='Created group count')
    groups: list[PurchaseDecisionSubmitGroupModel] = Field(default_factory=list, description='Created groups')
    auto_route_results: list[PurchaseDecisionAutoRouteResultModel] = Field(
        default_factory=list,
        description='Auto route results after split confirmation',
    )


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
    order_id: int | None = Field(default=None, description='Generated purchase order ID')
    order_no: str | None = Field(default=None, description='Generated purchase order no')
    can_create_order: bool = Field(default=False, description='Whether order can be created')
    order_create_block_reason: str | None = Field(default=None, description='Reason why order creation is blocked')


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
    drawing_status: str | None = Field(default=None, description='Drawing status')
    drawing_status_label: str | None = Field(default=None, description='Drawing status label')
    drawing_source: str | None = Field(default=None, description='Drawing source')
    drawing_preview_url: str | None = Field(default=None, description='Drawing preview url')
    drawing_download_url: str | None = Field(default=None, description='Drawing download url')
    drawing_file_name: str | None = Field(default=None, description='Drawing file name')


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
    quote_status: str | None = Field(default=None, description='Candidate quote status')
    quote_status_label: str | None = Field(default=None, description='Candidate quote status label')
    price_source: str | None = Field(default=None, description='Candidate price source')
    price_source_label: str | None = Field(default=None, description='Candidate price source label')
    price_effective_date: datetime | None = Field(default=None, description='Candidate price effective date')
    price_expire_date: datetime | None = Field(default=None, description='Candidate price expire date')
    quoted_at: datetime | None = Field(default=None, description='Supplier quoted at')
    quoted_supplier_count: int = Field(default=0, description='Quoted supplier count in this group')


class PurchaseDecisionRouteSupplierModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    rank_no: int | None = Field(default=None, description='Candidate rank')
    price: float | None = Field(default=None, description='Resolved group price')
    price_status: Literal['priced', 'unpriced', 'partial_priced'] = Field(description='Supplier price status')
    missing_detail_count: int = Field(default=0, description='Missing priced detail count')


class PurchaseDecisionRoutePreviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    route_status: Literal['direct_award', 'inquiry_required', 'manual_review', 'blocked'] = Field(
        description='ERP authoritative route status'
    )
    price_status: Literal['priced', 'unpriced', 'partial_priced', 'blocked'] = Field(description='Price status')
    route_reason: str = Field(description='Route reason')
    blocked_reason: str | None = Field(default=None, description='Blocked reason')
    delivery_date: datetime | None = Field(default=None, description='Delivery date used by decision')
    pricing_mode: str | None = Field(default=None, description='Pricing mode')
    recommended_supplier_id: int | None = Field(default=None, description='Recommended supplier ID')
    recommended_supplier_name: str | None = Field(default=None, description='Recommended supplier name')
    suggested_price: float | None = Field(default=None, description='Suggested price')
    final_confirmed_price: float | None = Field(default=None, description='Final confirmed price')
    can_confirm_decision: bool = Field(default=False, description='Whether ERP decision can be confirmed')
    can_create_order: bool = Field(default=False, description='Whether order can be created after decision')
    should_dispatch_quote: bool = Field(default=False, description='Whether supplier quote dispatch is needed')
    supplier_count: int = Field(default=0, description='Supplier count')
    priced_supplier_count: int = Field(default=0, description='Fully priced supplier count')
    partial_supplier_count: int = Field(default=0, description='Partially priced supplier count')
    unpriced_supplier_count: int = Field(default=0, description='Unpriced supplier count')
    candidate_suppliers: list[PurchaseDecisionRouteSupplierModel] = Field(
        default_factory=list,
        description='Candidate supplier route details',
    )
    decision_payload: dict[str, Any] | None = Field(default=None, description='Suggested decision payload')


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
    can_create_order: bool = Field(default=False, description='Whether order can be created')
    order_create_block_reason: str | None = Field(default=None, description='Reason why order creation is blocked')
    order_id: int | None = Field(default=None, description='Generated order ID')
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


class PurchaseDecisionGroupInquirySendModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    quote_deadline: datetime | None = Field(default=None, description='Quote deadline')


class PurchaseDecisionGroupInquirySupplierResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='Target supplier ID')
    supplier_name: str | None = Field(default=None, description='Target supplier name')
    dispatch_id: int = Field(description='Created or reused dispatch ID')
    status: str = Field(description='Dispatch status')
    reused: bool = Field(default=False, description='Whether reused existing dispatch')


class PurchaseDecisionGroupInquirySendResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    supplier_count: int = Field(default=0, description='Candidate supplier count')
    dispatch_count: int = Field(default=0, description='Created or reused dispatch count')
    suppliers: list[PurchaseDecisionGroupInquirySupplierResultModel] = Field(
        default_factory=list,
        description='Inquiry dispatch results by supplier',
    )


class PurchaseDecisionConfirmResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int = Field(description='Split group ID')
    group_no: str = Field(description='Split group no')
    group_status: str = Field(description='Group status')
    decision_confirmed_at: datetime | None = Field(default=None, description='Decision confirmed at')
