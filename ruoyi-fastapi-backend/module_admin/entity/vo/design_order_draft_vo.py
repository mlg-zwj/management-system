from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignOrderDraftModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="Primary key")
    draft_no: str | None = Field(default=None, description="Draft no")
    session_id: int | None = Field(default=None, description="Design upload session ID")
    legacy_request_id: int | None = Field(default=None, description="Legacy purchase request ID before migration")
    legacy_request_no: str | None = Field(default=None, description="Legacy purchase request no before migration")
    mold_code: str | None = Field(default=None, description="Mold code")
    sheet_type: str | None = Field(default=None, description="Sheet type")
    file_name: str | None = Field(default=None, description="Uploaded file name")
    parsed_payload_json: str | None = Field(default=None, description="Parsed preview rows JSON")
    tech_requirements_json: str | None = Field(default=None, description="Technical requirements JSON")
    design_order_type: str | None = Field(default=None, description="Design upload business type")
    design_order_sub_type: str | None = Field(default=None, description="Design upload business sub type")
    urgency_level: str | None = Field(default=None, description="Urgency level")
    expected_date: datetime | None = Field(default=None, description="Expected arrival date")
    status: str | None = Field(default=None, description="Draft status")
    approval_user_id: int | None = Field(default=None, description="Approval user ID")
    approval_user_name: str | None = Field(default=None, description="Approval user name")
    approval_time: datetime | None = Field(default=None, description="Approval time")
    reject_reason: str | None = Field(default=None, description="Reject reason")
    converted_request_id: int | None = Field(default=None, description="Converted purchase request ID")
    converted_request_no: str | None = Field(default=None, description="Converted purchase request no")
    remark: str | None = Field(default=None, description="Remark")
    created_by: int | None = Field(default=None, description="Created by")
    updated_by: int | None = Field(default=None, description="Updated by")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=None, description="Deleted flag")


class DesignOrderDraftPageQueryModel(DesignOrderDraftModel):
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")
