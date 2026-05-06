from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignUploadParseResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(default=0, description="会话ID")
    file_name: str = Field(description="文件名")
    sheet_type: str = Field(description="清单类型")
    mold_code: str | None = Field(default=None, description="模具号")
    mold_code_matched: bool = Field(default=False, description="模具号是否识别成功")
    warnings: list[str] = Field(default_factory=list, description="告警列表")
    errors: list[str] = Field(default_factory=list, description="错误列表")
    preview_rows: list[dict] = Field(default_factory=list, description="预览明细")
    can_import: bool = Field(default=False, description="是否可导入")
    has_existing_purchase_context: bool = Field(default=False, description="是否已有采购上下文")


class DesignUploadValidateRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int | None = Field(default=None, description="会话ID")
    sheet_type: str = Field(description="清单类型")
    mold_code: str | None = Field(default=None, description="模具号")
    preview_rows: list[dict] = Field(default_factory=list, description="预览明细")


class DesignUploadConfirmImportRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(description="会话ID")
    sheet_type: str = Field(description="清单类型")
    mold_code: str | None = Field(default=None, description="模具号")
    preview_rows: list[dict] = Field(default_factory=list, description="预览明细")


class DesignUploadChangeSubmitRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    session_id: int = Field(description="会话ID")
    sheet_type: str = Field(description="清单类型")
    mold_code: str | None = Field(default=None, description="模具号")
    change_type: str = Field(description="变更主类型")
    change_sub_type: str | None = Field(default=None, description="变更子类型")
    reason: str = Field(description="变更原因")
    urgency: str = Field(description="紧急程度")
    preview_rows: list[dict] = Field(default_factory=list, description="预览明细")
