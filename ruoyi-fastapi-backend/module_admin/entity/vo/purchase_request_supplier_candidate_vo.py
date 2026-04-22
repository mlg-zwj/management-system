from datetime import datetime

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
    rank_score: float | None = Field(default=None, description='Rank score')
    total_score: float | None = Field(default=None, description='Total score')
    match_reason: str | None = Field(default=None, description='Match reason')
    source_type: str | None = Field(default=None, description='Source type')
    rank_no: int | None = Field(default=None, description='Rank number')
    is_final: int | None = Field(default=None, description='Is final')
    rule_version: str | None = Field(default=None, description='Rule version')
    created_by: int | None = Field(default=None, description='Created by')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class PurchaseRequestSupplierMatchRuleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    material_category: str | None = Field(default=None, description='Material category')
    material_id: int | None = Field(default=None, description='Material ID')
    supplier_id: int | None = Field(default=None, description='Supplier ID')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    priority: int | None = Field(default=None, description='Priority')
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
