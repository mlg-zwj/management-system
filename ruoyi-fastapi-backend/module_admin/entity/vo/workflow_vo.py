from datetime import datetime
from typing import Any, Optional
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
    selection_mode: Optional[str] = None
    allow_submitter_override: Optional[int] = None
    comment_required: Optional[int] = None
    node_config_json: Optional[str] = None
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
    template_code: Optional[str] = None
    template_version: Optional[int] = None
    business_type: Optional[str] = None
    business_id: Optional[int] = None
    business_no: Optional[str] = None
    title: Optional[str] = None
    initiator_id: Optional[int] = None
    initiator_name: Optional[str] = None
    current_node_id: Optional[int] = None
    current_node_name: Optional[str] = None
    status: Optional[str] = None
    approval_plan_json: Optional[str] = None
    cc_plan_json: Optional[str] = None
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


class ApproverOverrideModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    node_code: str = Field(description='节点编码')
    role_ids: list[int] = Field(default_factory=list, description='角色ID列表')
    user_ids: list[int] = Field(default_factory=list, description='审批用户ID列表')


class StartProcessModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_code: str = Field(description='流程编码')
    business_type: str = Field(description='业务类型')
    business_id: int = Field(description='业务ID')
    business_no: Optional[str] = Field(default=None, description='业务单号')
    title: Optional[str] = Field(default=None, description='审批标题')
    approver_overrides: list['ApproverOverrideModel'] = Field(default_factory=list, description='发起时指定审批人')
    cc_user_ids: list[int] = Field(default_factory=list, description='抄送用户ID')
    payload: dict[str, Any] = Field(default_factory=dict, description='业务载荷快照')


class ApproveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int = Field(description='待办任务ID')
    action: str = Field(description='操作：approve-通过, reject-驳回, transfer-转交')
    comment: Optional[str] = Field(default=None, description='审批意见')
    transfer_to: Optional[int] = Field(default=None, description='转交目标用户ID')


class DeleteProcessDefinitionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='需要删除的流程定义ID')


class CcTaskPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    status: Optional[str] = None
    business_type: Optional[str] = None
    cc_user_id: Optional[int] = None
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class WorkflowBusinessProgressQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    business_type: str = Field(description='业务类型')
    business_id: int = Field(description='业务ID')


class RoleUserModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    user_id: int
    user_name: str
    nick_name: Optional[str] = None
    role_id: int
    role_name: Optional[str] = None


class WorkflowLaunchCandidateUserModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    user_id: int
    user_name: str
    nick_name: Optional[str] = None
    role_id: Optional[int] = None
    role_name: Optional[str] = None
    dept_id: Optional[int] = None
    dept_name: Optional[str] = None
    post_ids: list[int] = Field(default_factory=list)
    post_names: list[str] = Field(default_factory=list)


class WorkflowLaunchRoleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    role_id: int
    role_name: Optional[str] = None
    role_key: Optional[str] = None
    candidate_users: list[WorkflowLaunchCandidateUserModel] = Field(default_factory=list)


class WorkflowLaunchNodeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    node_id: int
    node_code: Optional[str] = None
    node_name: Optional[str] = None
    node_type: Optional[str] = None
    node_order: Optional[int] = None
    approver_type: Optional[str] = None
    role_ids: list[int] = Field(default_factory=list)
    approver_user_ids: list[int] = Field(default_factory=list)
    selection_mode: str = 'role_auto'
    allow_submitter_override: bool = False
    comment_required: bool = False
    node_config: dict[str, Any] = Field(default_factory=dict)
    roles: list[WorkflowLaunchRoleModel] = Field(default_factory=list)
    candidate_users: list[WorkflowLaunchCandidateUserModel] = Field(default_factory=list)


class WorkflowLaunchConfigModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process: ProcessDefinitionModel
    nodes: list[WorkflowLaunchNodeModel] = Field(default_factory=list)
