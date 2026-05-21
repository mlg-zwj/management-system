from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestSupplierCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_detail_id: int | None = Field(default=None, description='Purchase request detail ID')
    material_id: int | None = Field(default=None, description='Material ID')
    material_category: str | None = Field(default=None, description='Material category')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    match_score: float | None = Field(default=None, description='Match score')
    price_score: float | None = Field(default=None, description='Price score')
    delivery_score: float | None = Field(default=None, description='Delivery score')
    quality_score: float | None = Field(default=None, description='Quality score')
    cooperation_score: float | None = Field(default=None, description='Cooperation score')
    manual_adjust_score: float | None = Field(default=None, description='Manual adjust score')
    rank_score: float | None = Field(default=None, description='Rank score')
    total_score: float | None = Field(default=None, description='Total score')
    match_reason: str | None = Field(default=None, description='Match reason')
    source_type: str | None = Field(default=None, description='Source type')
    rank_no: int | None = Field(default=None, description='Rank number')
    is_final: int | None = Field(default=None, description='Is final')
    rule_version: str | None = Field(default=None, description='Rule version')
    created_by: int | None = Field(default=None, description='Created by')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_by: int | None = Field(default=None, description='Updated by')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class PurchaseRequestSupplierMatchRuleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    material_category: str | None = Field(default=None, description='Material category')
    material_id: int | None = Field(default=None, description='Material ID')
    supplier_id: int | None = Field(default=None, description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    priority: int | None = Field(default=None, description='Priority')
    keyword_text: str | None = Field(default=None, description='Keyword text')
    is_exact: int | None = Field(default=None, description='Is exact keyword match')
    start_date: date | None = Field(default=None, description='Rule start date')
    end_date: date | None = Field(default=None, description='Rule end date')
    force_split: int | None = Field(default=None, description='Force split flag')
    category_name: str | None = Field(default=None, description='Formal category name')
    match_scope: str | None = Field(default=None, description='Keyword match scope')
    group_prefix: str | None = Field(default=None, description='Split group prefix')
    legacy_category_name: str | None = Field(default=None, description='Legacy category name')
    source_system: str | None = Field(default=None, description='Source system')
    source_rule_id: int | None = Field(default=None, description='Source rule ID')
    status: str | None = Field(default=None, description='Status')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseRequestSupplierMatchResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_detail_id: int | None = Field(default=None, description='Purchase request detail ID')
    matched_count: int = Field(default=0, description='Matched candidate count')
    message: str | None = Field(default=None, description='Message')


class PurchaseRequestSupplierBatchMatchResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_id: int | None = Field(default=None, description='Purchase request ID')
    detail_count: int = Field(default=0, description='Detail count')
    matched_detail_count: int = Field(default=0, description='Matched detail count')
    total_candidate_count: int = Field(default=0, description='Total candidate count')
    results: list[PurchaseRequestSupplierMatchResultModel] = Field(default_factory=list, description='Results')


class PurchaseRequestSupplierDecisionConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    partner_id: int = Field(description='Supplier ID')
    decision_remark: str | None = Field(default=None, description='Decision remark')


class PurchaseRequestSupplierDecisionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_detail_id: int | None = Field(default=None, description='Purchase request detail ID')
    candidate_id: int | None = Field(default=None, description='Candidate ID')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    decision_type: str | None = Field(default=None, description='Decision type')
    supplier_source: str | None = Field(default=None, description='Supplier source')
    source_type: str | None = Field(default=None, description='Candidate source type')
    rank_no: int | None = Field(default=None, description='Rank number')
    match_score: float | None = Field(default=None, description='Match score')
    rank_score: float | None = Field(default=None, description='Rank score')
    total_score: float | None = Field(default=None, description='Total score')
    decision_remark: str | None = Field(default=None, description='Decision remark')
    confirmed_by: int | None = Field(default=None, description='Confirmed by')
    confirmed_at: datetime | None = Field(default=None, description='Confirmed at')
    created_at: datetime | None = Field(default=None, description='Created at')


class PurchaseRequestSupplierDecisionResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_id: int | None = Field(default=None, description='Purchase request ID')
    request_detail_id: int | None = Field(default=None, description='Purchase request detail ID')
    partner_id: int | None = Field(default=None, description='Supplier ID')
    partner_name: str | None = Field(default=None, description='Supplier name')
    supplier_source: str | None = Field(default=None, description='Supplier source')
    supplier_confirmed_flag: int = Field(default=0, description='Supplier confirmed flag')
    decision_type: str | None = Field(default=None, description='Decision type')
