from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseApprovalTodoQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='current page number')
    page_size: int = Field(default=10, description='page size')
    request_no: str | None = Field(default=None, description='purchase request number')
    applicant_name: str | None = Field(default=None, description='applicant name')


class PurchaseApprovalActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int | None = Field(default=None, description='todo task id')
    request_id: int | None = Field(default=None, description='purchase request id')
    source_mode: str | None = Field(default=None, description='todo source mode')
    expected_date: str | None = Field(default=None, description='expected arrival date')
    comment: str | None = Field(default=None, description='approval comment')
