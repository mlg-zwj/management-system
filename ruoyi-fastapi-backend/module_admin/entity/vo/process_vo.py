from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcessModel(BaseModel):
    """
    Process master data model.
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    process_no: str | None = Field(default=None, description='Process number')
    process_name: str | None = Field(default=None, description='Process name')
    description: str | None = Field(default=None, description='Description')
    is_standard: int | None = Field(default=0, description='Whether the process is standard')
    version: str | None = Field(default=None, description='Version')
    total_hours: Decimal | None = Field(default=None, description='Total hours')
    created_at: datetime | None = Field(default=None, description='Created time')
    updated_at: datetime | None = Field(default=None, description='Updated time')
    is_deleted: int | None = Field(default=0, description='Soft delete flag')


class ProcessQueryModel(ProcessModel):
    """
    Process query model.
    """

    # Query requests should not filter by standard flag unless the user explicitly passes it.
    is_standard: int | None = Field(default=None, description='Whether the process is standard')
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class ProcessPageQueryModel(ProcessQueryModel):
    """
    Process paginated query model.
    """

    page_num: int = Field(default=1, description='Current page number')
    page_size: int = Field(default=10, description='Page size')


class DeleteProcessModel(BaseModel):
    """
    Delete process request model.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='Comma-separated process IDs')
