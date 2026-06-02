from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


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
    preview_rows: list[dict] = Field(default_factory=list, description="Preview rows")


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
