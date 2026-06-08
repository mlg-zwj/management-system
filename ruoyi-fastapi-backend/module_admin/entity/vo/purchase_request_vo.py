from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="Primary key")
    request_no: str | None = Field(default=None, description="Purchase request no")
    request_type: int | None = Field(default=None, description="Request type")
    title: str | None = Field(default=None, description="Purchase request title")
    total_amount: float | None = Field(default=None, description="Total amount")
    status: int | None = Field(default=None, description="Status")
    applicant_id: int | None = Field(default=None, description="Applicant ID")
    applicant_name: str | None = Field(default=None, description="Applicant name")
    department: str | None = Field(default=None, description="Department")
    expected_date: datetime | None = Field(default=None, description="Expected arrival date")
    approval_id: int | None = Field(default=None, description="Approval user ID")
    approval_name: str | None = Field(default=None, description="Approval user name")
    approval_time: datetime | None = Field(default=None, description="Approval time")
    workflow_instance_id: int | None = Field(default=None, description="Workflow instance ID")
    approval_status: str | None = Field(default=None, description="Approval status")
    approval_comment: str | None = Field(default=None, description="Latest approval comment")
    last_approval_time: datetime | None = Field(default=None, description="Latest approval action time")
    stage_snapshot: dict | None = Field(default=None, description="Unified stage snapshot")
    abnormal_flag: bool = Field(default=False, description="Whether abnormal")
    abnormal_reason: str | None = Field(default=None, description="Abnormal reason")
    abnormal_note: str | None = Field(default=None, description="Abnormal note")
    tech_requirements: dict | None = Field(default=None, description="Technical requirements snapshot")
    remark: str | None = Field(default=None, description="Remark")
    mold_no: str | None = Field(default=None, description="Mold no")
    material_category_summary: str | None = Field(default=None, description="Material category summary")
    procurement_strategy_summary: str | None = Field(default=None, description="Procurement strategy summary")
    decision_status: str | None = Field(default=None, description="Decision status")
    decision_status_label: str | None = Field(default=None, description="Decision status label")
    final_supplier_summary: str | None = Field(default=None, description="Final supplier summary")
    detail_count: int | None = Field(default=None, description="Detail count")
    confirmed_detail_count: int | None = Field(default=None, description="Confirmed detail count")
    current_stage_code: str | None = Field(default=None, description="Unified current stage code")
    current_stage_label: str | None = Field(default=None, description="Unified current stage label")
    current_status_label: str | None = Field(default=None, description="Unified current status label")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=None, description="Deleted flag")
    created_by: int | None = Field(default=None, description="Created by")
    updated_by: int | None = Field(default=None, description="Updated by")


class PurchaseRequestQueryModel(PurchaseRequestModel):
    begin_time: str | None = Field(default=None, description="Begin time")
    end_time: str | None = Field(default=None, description="End time")
    request_type_list: str | None = Field(default=None, description="Request type list")


class PurchaseRequestPageQueryModel(PurchaseRequestQueryModel):
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class DeletePurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description="IDs to delete")
