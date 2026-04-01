from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartCheckRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = None
    check_no: str | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    total_parts: int | None = 0
    complete_parts: int | None = 0
    incomplete_parts: int | None = 0
    complete_rate: int | None = 0
    check_result: int | None = 0
    status: int | None = 0
    checker_id: int | None = None
    checker_name: str | None = None
    check_time: datetime | None = None
    remark: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PartCheckRecordQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    check_no: str | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    check_result: int | None = None
    status: int | None = None


class PartCheckRecordPageQueryModel(PartCheckRecordQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class PartCheckDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = None
    record_id: int | None = None
    check_no: str | None = None
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    process_id: int | None = None
    process_name: str | None = None
    total_operations: int | None = 0
    completed_operations: int | None = 0
    progress: int | None = 0
    is_complete: int | None = 0
    remark: str | None = None
    created_at: datetime | None = None


class PartCheckDetailQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    record_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    is_complete: int | None = None


class PartCheckDetailPageQueryModel(PartCheckDetailQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeletePartCheckRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str | None = None
