from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcessOperationFaceModel(BaseModel):
    """Face-level details under a process operation."""

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="ID")
    process_operation_id: int | None = Field(default=None, description="Process operation ID")
    face_code: str | None = Field(default=None, description="Face code")
    face_name: str | None = Field(default=None, description="Face name")
    sequence: int | None = Field(default=0, description="Sequence")
    plan_hours: Decimal | None = Field(default=None, description="Face processing hours")
    base_plan_hours: Decimal | None = Field(default=None, description="Face processing hours before allowance factor")
    hour_factor: Decimal | None = Field(default=None, description="Allowance factor")
    plan_hours_formula: str | None = Field(default=None, description="Face processing hours formula")
    reserve_hours: Decimal | None = Field(default=None, description="Face reserve hours")
    reserve_hours_formula: str | None = Field(default=None, description="Face reserve hours formula")
    requires_program_sheet: int | None = Field(default=0, description="Requires program sheet")
    program_requirement_code: str | None = Field(default=None, description="Program requirement code")
    remark: str | None = Field(default=None, description="Remark")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=0, description="Soft delete flag")
