from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.repair_order_vo import RepairOrderModel


class RepairOrderPlanModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None)
    repair_order_id: int | None = Field(default=None)
    plan_version: int | None = Field(default=None)
    plan_title: str | None = Field(default=None)
    plan_content: str | None = Field(default=None)
    estimated_hours: Decimal | None = Field(default=None)
    estimated_finish_time: datetime | None = Field(default=None)
    need_reschedule: int | None = Field(default=None)
    schedule_impact_level: int | None = Field(default=None)
    review_status: int | None = Field(default=None)
    is_current: int | None = Field(default=None)
    submit_by: int | None = Field(default=None)
    submit_by_name: str | None = Field(default=None)
    submit_time: datetime | None = Field(default=None)
    review_time: datetime | None = Field(default=None)
    review_comment: str | None = Field(default=None)
    created_at: datetime | None = Field(default=None)


class RepairOrderReviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None)
    repair_order_id: int | None = Field(default=None)
    review_type: int | None = Field(default=None)
    review_node: str | None = Field(default=None)
    reviewer_id: int | None = Field(default=None)
    reviewer_name: str | None = Field(default=None)
    review_result: int | None = Field(default=None)
    review_comment: str | None = Field(default=None)
    reviewed_at: datetime | None = Field(default=None)


class RepairOrderProgressModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None)
    repair_order_id: int | None = Field(default=None)
    progress_stage: str | None = Field(default=None)
    progress_percent: int | None = Field(default=None)
    action_desc: str | None = Field(default=None)
    used_material: str | None = Field(default=None)
    used_tool: str | None = Field(default=None)
    reported_hours: Decimal | None = Field(default=None)
    report_user_id: int | None = Field(default=None)
    report_user_name: str | None = Field(default=None)
    report_time: datetime | None = Field(default=None)
    attachments: str | None = Field(default=None, description='附件列表，多个用逗号分隔')


class RepairOrderAcceptanceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None)
    repair_order_id: int | None = Field(default=None)
    acceptance_type: int | None = Field(default=None)
    acceptance_result: int | None = Field(default=None)
    acceptance_comment: str | None = Field(default=None)
    accepter_id: int | None = Field(default=None)
    accepter_name: str | None = Field(default=None)
    accepted_at: datetime | None = Field(default=None)


class RepairOrderActionLogModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None)
    repair_order_id: int | None = Field(default=None)
    action_code: str | None = Field(default=None)
    action_name: str | None = Field(default=None)
    from_status: int | None = Field(default=None)
    to_status: int | None = Field(default=None)
    action_content: str | None = Field(default=None)
    attachments: str | None = Field(default=None, description='附件列表，多个用逗号分隔')
    operator_id: int | None = Field(default=None)
    operator_name: str | None = Field(default=None)
    operator_dept_id: int | None = Field(default=None)
    created_at: datetime | None = Field(default=None)


class RepairOrderFlowDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    repair_order: RepairOrderModel | None = Field(default=None)
    plans: list[RepairOrderPlanModel] = Field(default_factory=list)
    reviews: list[RepairOrderReviewModel] = Field(default_factory=list)
    progress_list: list[RepairOrderProgressModel] = Field(default_factory=list)
    acceptances: list[RepairOrderAcceptanceModel] = Field(default_factory=list)
    actions: list[RepairOrderActionLogModel] = Field(default_factory=list)
    available_actions: list[str] = Field(default_factory=list)


class RepairOrderCommentActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    comment: str | None = Field(default=None, description='Action comment')
    attachments: list | None = Field(default=None, description='Attachments')


class RepairOrderDecisionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    passed: bool = Field(description='Whether action passes')
    comment: str | None = Field(default=None, description='Review comment')


class RepairOrderPlanSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    plan_title: str = Field(description='Plan title')
    plan_content: str = Field(description='Plan content')
    estimated_hours: Decimal | None = Field(default=None, description='Estimated hours')
    estimated_finish_time: datetime | None = Field(default=None, description='Estimated finish time')
    need_reschedule: int | None = Field(default=0, description='Need reschedule')
    schedule_impact_level: int | None = Field(default=1, description='Schedule impact level')


class RepairOrderProgressSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    progress_stage: str | None = Field(default=None, description='Progress stage')
    progress_percent: int | None = Field(default=None, description='Progress percent')
    action_desc: str = Field(description='Action description')
    used_material: str | None = Field(default=None, description='Used material')
    used_tool: str | None = Field(default=None, description='Used tool')
    reported_hours: Decimal | None = Field(default=None, description='Reported hours')
    attachments: list | None = Field(default=None, description='Attachments')


class RepairOrderAcceptanceSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    acceptance_type: int | None = Field(default=1, description='Acceptance type')
    passed: bool = Field(description='Whether acceptance passes')
    comment: str | None = Field(default=None, description='Acceptance comment')


class RepairOrderCloseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    reason: str = Field(description='Close reason')

    @field_validator('reason')
    @classmethod
    def validate_reason(cls, value: str) -> str:
        reason = str(value or '').strip()
        if not reason:
            raise ValueError('关闭原因为必填项')
        return reason
