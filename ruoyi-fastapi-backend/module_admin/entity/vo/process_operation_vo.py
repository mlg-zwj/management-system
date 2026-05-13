from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel


class ProcessOperationModel(BaseModel):
    """Process-operation relation model."""

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="ID")
    process_id: int | None = Field(default=None, description="Process ID")
    operation_id: int | None = Field(default=None, description="Operation ID")
    operation_no: str | None = Field(default=None, description="Operation number")
    operation_name: str | None = Field(default=None, description="Operation name")
    sequence: int | None = Field(default=0, description="Sequence")
    hours: Decimal | None = Field(default=None, description="Processing hours")
    base_hours: Decimal | None = Field(default=None, description="Processing hours before allowance factor")
    hour_factor: Decimal | None = Field(default=None, description="Allowance factor")
    hours_formula: str | None = Field(default=None, description="Processing hours formula")
    reserve_hours: Decimal | None = Field(default=None, description="Reserve hours")
    reserve_hours_formula: str | None = Field(default=None, description="Reserve hours formula")
    faces: list[ProcessOperationFaceModel] = Field(default_factory=list, description="Face details")
    is_outsourceable: int | None = Field(default=0, description="Outsourceable")
    supports_face_detail: int | None = Field(default=0, description="Supports face details")
    requires_face_detail: int | None = Field(default=0, description="Requires face details")
    workstation: str | None = Field(default=None, description="Workstation")
    requires_program_sheet: int | None = Field(default=0, description="Requires program sheet")
    program_sheet_type: str | None = Field(default=None, description="Program sheet type")
    program_check_mode: str | None = Field(default=None, description="Program check mode")
    operation_status: str | None = Field(default=None, description="Operation status")
    matched_requirement_codes: list[str] = Field(default_factory=list, description="Matched requirement codes")
    matched_program_names_by_code: dict[str, list[str]] = Field(
        default_factory=dict, description="Matched NC program names by face code"
    )
    missing_requirement_codes: list[str] = Field(default_factory=list, description="Missing requirement codes")
    missing_program_names: list[str] = Field(default_factory=list, description="Missing NC program names")
    missing_program_names_by_code: dict[str, list[str]] = Field(
        default_factory=dict, description="Missing NC program names by face code"
    )
    program_sheet_file_name: str | None = Field(default=None, description="Program sheet file name")
    program_sheet_check_message: str | None = Field(default=None, description="Program sheet check message")
    equipment_type_id: int | None = Field(default=None, description="Equipment type ID")
    jigs_tools: str | None = Field(default=None, description="Jigs and tools")
    quality_std: str | None = Field(default=None, description="Quality standard")
    description: str | None = Field(default=None, description="Description")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=0, description="Soft delete flag")


class ProcessOperationCreateModel(BaseModel):
    """Create process-operation relation model."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_id: int = Field(description="Process ID")
    operation_id: int = Field(description="Operation ID")
    sequence: int | None = Field(default=0, description="Sequence")
    hours: Decimal | None = Field(default=None, description="Processing hours")
    hours_formula: str | None = Field(default=None, description="Processing hours formula")
    reserve_hours: Decimal | None = Field(default=None, description="Reserve hours")
    reserve_hours_formula: str | None = Field(default=None, description="Reserve hours formula")
    faces: list[ProcessOperationFaceModel] = Field(default_factory=list, description="Face details")
    is_outsourceable: int | None = Field(default=0, description="Outsourceable")
    supports_face_detail: int | None = Field(default=0, description="Supports face details")
    requires_face_detail: int | None = Field(default=0, description="Requires face details")
    workstation: str | None = Field(default=None, description="Workstation")
    requires_program_sheet: int | None = Field(default=0, description="Requires program sheet")
    program_sheet_type: str | None = Field(default=None, description="Program sheet type")
    program_check_mode: str | None = Field(default=None, description="Program check mode")
    matched_program_names_by_code: dict[str, list[str]] = Field(
        default_factory=dict, description="Matched NC program names by face code"
    )
    equipment_type_id: int | None = Field(default=None, description="Equipment type ID")
    jigs_tools: str | None = Field(default=None, description="Jigs and tools")
    quality_std: str | None = Field(default=None, description="Quality standard")
    description: str | None = Field(default=None, description="Description")
