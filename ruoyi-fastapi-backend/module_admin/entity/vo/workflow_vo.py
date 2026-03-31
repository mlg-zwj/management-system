from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcessDefinitionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    process_code: Optional[str] = None
    process_name: Optional[str] = None
    process_type: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    version: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None


class ProcessDefinitionPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_code: Optional[str] = None
    process_name: Optional[str] = None
    process_type: Optional[str] = None
    status: Optional[str] = None
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class NodeDefinitionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    process_id: Optional[int] = None
    node_code: Optional[str] = None
    node_name: Optional[str] = None
    node_type: Optional[str] = None
    node_order: Optional[int] = None
    approver_type: Optional[str] = None
    approver_ids: Optional[str] = None
    role_ids: Optional[str] = None
    next_node_id: Optional[int] = None
    reject_node_id: Optional[int] = None
    timeout_hours: Optional[int] = None
    timeout_action: Optional[str] = None


class ProcessInstanceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    process_id: Optional[int] = None
    process_code: Optional[str] = None
    process_name: Optional[str] = None
    business_type: Optional[str] = None
    business_id: Optional[int] = None
    business_no: Optional[str] = None
    title: Optional[str] = None
    initiator_id: Optional[int] = None
    initiator_name: Optional[str] = None
    current_node_id: Optional[int] = None
    current_node_name: Optional[str] = None
    status: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    created_at: Optional[datetime] = None


class ProcessInstancePageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_type: Optional[str] = None
    business_type: Optional[str] = None
    status: Optional[str] = None
    initiator_id: Optional[int] = None
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class ApprovalRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    instance_id: Optional[int] = None
    node_id: Optional[int] = None
    node_name: Optional[str] = None
    approver_id: Optional[int] = None
    approver_name: Optional[str] = None
    action: Optional[str] = None
    comment: Optional[str] = None
    attachment: Optional[str] = None
    action_time: Optional[datetime] = None
    created_at: Optional[datetime] = None


class TodoTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: Optional[int] = None
    instance_id: Optional[int] = None
    node_id: Optional[int] = None
    node_name: Optional[str] = None
    business_type: Optional[str] = None
    business_id: Optional[int] = None
    business_no: Optional[str] = None
    title: Optional[str] = None
    assignee_id: Optional[int] = None
    assignee_name: Optional[str] = None
    status: Optional[str] = None
    due_time: Optional[datetime] = None
    created_at: Optional[datetime] = None


class TodoTaskPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    business_type: Optional[str] = None
    status: Optional[str] = None
    assignee_id: Optional[int] = None
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class StartProcessModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_code: str = Field(description='流程编码')
    business_type: str = Field(description='业务类型')
    business_id: int = Field(description='业务ID')
    business_no: Optional[str] = Field(default=None, description='业务单号')
    title: Optional[str] = Field(default=None, description='审批标题')


class ApproveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int = Field(description='待办任务ID')
    action: str = Field(description='操作：approve-通过, reject-驳回, transfer-转交')
    comment: Optional[str] = Field(default=None, description='审批意见')
    transfer_to: Optional[int] = Field(default=None, description='转交目标用户ID')


class DeleteProcessDefinitionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='需要删除的流程定义ID')
