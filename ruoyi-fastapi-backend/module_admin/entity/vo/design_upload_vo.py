from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.workflow_vo import ApproverOverrideModel


class DesignUploadParseResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(default=0, description="Session ID")
    file_name: str = Field(description="File name")
    sheet_type: str = Field(description="Sheet type")
    mold_code: str | None = Field(default=None, description="Mold code")
    mold_code_matched: bool = Field(default=False, description="Whether mold code was matched")
    warnings: list[str] = Field(default_factory=list, description="Warnings")
    errors: list[str] = Field(default_factory=list, description="Errors")
    tech_requirements: dict | None = Field(default=None, description="Technical requirements")
    technical_requirements: list[str] = Field(default_factory=list, description="Technical requirements lines")
    preview_rows: list[dict] = Field(default_factory=list, description="Preview rows")
    can_import: bool = Field(default=False, description="Whether import is allowed")
    duplicate_upload: bool = Field(default=False, description="Whether upload duplicates a historical request")
    duplicate_request_no: str | None = Field(default=None, description="Historical duplicate request no")
    total_quantity: float = Field(default=0, description="Total quantity")
    expected_date: str | None = Field(default=None, description="Default expected date")
    has_existing_purchase_context: bool = Field(default=False, description="Whether purchase context already exists")
    existing_orders: dict | None = Field(default=None, description="Existing purchase order summaries")


class DesignUploadValidateRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int | None = Field(default=None, description="Session ID")
    sheet_type: str = Field(description="Sheet type")
    mold_code: str | None = Field(default=None, description="Mold code")
    preview_rows: list[dict] = Field(default_factory=list, description="Preview rows")


class DesignUploadConfirmImportRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(description="Session ID")
    sheet_type: str = Field(description="Sheet type")
    mold_code: str | None = Field(default=None, description="Mold code")
    design_order_type: str = Field(default="new_model", description="Design upload business type")
    design_order_sub_type: str | None = Field(default=None, description="Design upload business sub type")
    urgency_level: str = Field(default="normal", description="Urgency level")
    expected_date: str | None = Field(default=None, description="Designer confirmed expected date")
    import_mode: str = Field(default="new_request", description="Import mode")
    has_existing_purchase_context: bool = Field(default=False, description="Whether purchase context already exists")
    approver_overrides: list[ApproverOverrideModel] = Field(default_factory=list, description="Submitter selected approvers")
    preview_rows: list[dict] = Field(default_factory=list, description="Preview rows")


class DesignMoldRepairExceptionItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    exception_id: int | None = Field(default=None, description="Created exception ID")
    part_key: str | None = Field(default=None, description="Part key")
    part_no: str | None = Field(default=None, description="Part no")
    change_type: str | None = Field(default=None, description="Change type")
    summary: str | None = Field(default=None, description="Change summary")
    material: str | None = Field(default=None, description="Material")


class DesignMoldRepairResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    file_name: str = Field(description="Uploaded file name")
    factory_model: str = Field(description="Factory mold code")
    old_dxf: str | None = Field(default=None, description="Matched old DXF path")
    summary_modify: int = Field(default=0, description="Modified part count")
    summary_add: int = Field(default=0, description="Added part count")
    summary_delete: int = Field(default=0, description="Deleted part count")
    total_exceptions: int = Field(default=0, description="Created exception count")
    exceptions: list[DesignMoldRepairExceptionItemModel] = Field(default_factory=list, description="Created exceptions")
    items: list[dict] = Field(default_factory=list, description="Parsed change items")
    warnings: list[str] = Field(default_factory=list, description="Warnings")
    message: str = Field(default="", description="Result message")


class DesignUploadChangeSubmitRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(description="Session ID")
    sheet_type: str = Field(description="Sheet type")
    mold_code: str | None = Field(default=None, description="Mold code")
    change_type: str = Field(description="Change type")
    change_sub_type: str | None = Field(default=None, description="Change sub type")
    reason: str = Field(description="Change reason")
    urgency: str = Field(description="Urgency")
    preview_rows: list[dict] = Field(default_factory=list, description="Preview rows")
