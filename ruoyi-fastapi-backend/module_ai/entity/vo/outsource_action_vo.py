from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

OutsourceAiActionName = Literal[
    'submit_decision',
    'batch_inquiry',
]


class OutsourceAiActionRequestModel(BaseModel):
    """Outsource write actions invoked from the Agent conversation."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    action: OutsourceAiActionName = Field(..., description='Action name')
    question: str | None = Field(default=None, description='Original user question')
    project_no: str | None = Field(default=None, description='Entrust project number, e.g. E26-0001')
    project_id: int | None = Field(default=None, description='Entrust project ID')
    supplier_ids: list[int] = Field(default_factory=list, description='Target processor supplier IDs')
    max_suppliers: int = Field(default=5, ge=1, le=20, description='Auto-pick top N processors when supplierIds empty')
    title: str | None = Field(default=None, description='Inquiry title')
    deadline: date | None = Field(default=None, description='Quote deadline')
    logistics_company: str | None = Field(default=None, description='Logistics company for material_ship')
    tracking_no: str | None = Field(default=None, description='Tracking number for material_ship')
    remark: str | None = Field(default=None, description='Optional remark')
    mold_no: str | None = Field(default=None, description='Mold number, e.g. M250238')
    description: str | None = Field(default=None, description='Exception description for report_exception')
    exception_type: str | None = Field(default=None, description='Exception type hint: delay/other')
    severity: str | None = Field(default=None, description='Exception severity: normal/urgent')
    confirm: bool = Field(default=False, description='Must be true to execute write actions')
