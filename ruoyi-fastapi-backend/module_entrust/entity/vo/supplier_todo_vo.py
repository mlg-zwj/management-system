"""
加工商待办 VO
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class SupplierTodoQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1)
    status: Optional[str] = None
    todo_type: Optional[str] = None


class SupplierTodoCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int
    todo_type: str
    title: str
    description: Optional[str] = None
    ref_type: Optional[str] = None
    ref_id: Optional[int] = None
    due_at: Optional[datetime] = None
    remind_after_hours: Optional[int] = None
    payload: Optional[dict[str, Any]] = None
    created_by: Optional[int] = None


class SupplierTodoCompleteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    response_data: Optional[dict[str, Any]] = None
    accepted: Optional[bool] = None
    reason: Optional[str] = None
    action: Optional[str] = None
    decision: Optional[str] = None
    reply_type: Optional[str] = None

    def normalized_response_data(self) -> Optional[dict[str, Any]]:
        if self.response_data is not None:
            return self.response_data
        data = self.model_dump(exclude={'response_data'}, exclude_none=True)
        return data or None


class FollowupRespondModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    affects_delivery: bool = False
    new_delivery_date: Optional[datetime] = None
    remark: Optional[str] = None


class SupplierTodoRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    supplier_id: int
    todo_type: str
    title: str
    description: Optional[str] = None
    ref_type: Optional[str] = None
    ref_id: Optional[int] = None
    status: str
    due_at: Optional[datetime] = None
    remind_after_hours: Optional[int] = None
    remind_count: int = 0
    last_reminded_at: Optional[datetime] = None
    payload: Optional[dict[str, Any]] = None
    response_data: Optional[dict[str, Any]] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class SupplierTodoStatsModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    total: int = 0
    pending: int = 0
    inquiry_response: int = 0
    order_accept: int = 0
    followup_response: int = 0
    progress_report: int = 0
    material_receipt_confirm: int = 0
    bell_pending: int = 0
