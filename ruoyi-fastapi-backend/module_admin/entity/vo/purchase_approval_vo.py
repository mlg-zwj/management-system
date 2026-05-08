from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseApprovalTodoQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')
    request_no: str | None = Field(default=None, description='申请单号')
    applicant_name: str | None = Field(default=None, description='申请人')


class PurchaseApprovalActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int | None = Field(default=None, description='待办任务ID')
    request_id: int | None = Field(default=None, description='采购申请ID')
    source_mode: str | None = Field(default=None, description='待办来源模式')
    comment: str | None = Field(default=None, description='审批意见')
