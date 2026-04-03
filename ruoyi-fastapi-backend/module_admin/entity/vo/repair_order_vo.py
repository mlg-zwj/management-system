from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class RepairOrderModel(BaseModel):
    """
    Repair order base model.
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    repair_no: str | None = Field(default=None, description='Repair order number')
    target_level: int | None = Field(default=None, description='1-project 2-mold 3-part')
    project_id: int | None = Field(default=None, description='Project id')
    mold_id: int | None = Field(default=None, description='Mold id')
    part_id: int | None = Field(default=None, description='Part id')
    process_id: str | None = Field(default=None, description='Process id')
    operation_id: int | None = Field(default=None, description='Operation id')
    source_type: str | None = Field(default=None, description='Source type')
    source_id: int | None = Field(default=None, description='Source id')
    project_display: str | None = Field(default=None, description='Project display text')
    mold_display: str | None = Field(default=None, description='Mold display text')
    part_display: str | None = Field(default=None, description='Part display text')
    abnormal_stage: int | None = Field(default=None, description='Abnormal stage')
    abnormal_type: str | None = Field(default=None, description='Abnormal type')
    abnormal_desc: str | None = Field(default=None, description='Abnormal description')
    evidence_files: str | None = Field(default=None, description='Evidence files')
    priority: int | None = Field(default=None, description='Priority')
    repair_level: int | None = Field(default=None, description='Repair complexity')
    status: int | None = Field(default=None, description='Status')
    flow_type: str | None = Field(default=None, description='Flow type')
    current_node: str | None = Field(default=None, description='Current node')
    overdue_level: int | None = Field(default=None, description='Overdue level')
    responsible_dept_id: int | None = Field(default=None, description='Responsible dept id')
    responsible_user_id: int | None = Field(default=None, description='Responsible user id')
    assist_dept_ids: str | None = Field(default=None, description='Assist dept ids')
    responsible_dept_name: str | None = Field(default=None, description='Responsible dept name')
    responsible_user_name: str | None = Field(default=None, description='Responsible user name')
    assist_dept_names: str | None = Field(default=None, description='Assist dept names')
    submit_time: datetime | None = Field(default=None, description='Submit time')
    plan_deadline: datetime | None = Field(default=None, description='Plan deadline')
    actual_finish_time: datetime | None = Field(default=None, description='Actual finish time')
    accept_time: datetime | None = Field(default=None, description='Accept time')
    is_schedule_locked: int | None = Field(default=None, description='Is schedule locked')
    schedule_handle_type: int | None = Field(default=None, description='Schedule handle type')
    design_change_impact_flag: int | None = Field(default=None, description='Design change impact flag')
    design_change_impact_note: str | None = Field(default=None, description='Design change impact note')
    remark: str | None = Field(default=None, description='Remark')
    close_reason: str | None = Field(default=None, description='Close reason')
    closed_at: datetime | None = Field(default=None, description='Closed at')
    archived_at: datetime | None = Field(default=None, description='Archived at')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')
    is_deleted: int | None = Field(default=None, description='Soft delete flag')
    created_by: int | None = Field(default=None, description='Created by')
    updated_by: int | None = Field(default=None, description='Updated by')


class RepairOrderQueryModel(RepairOrderModel):
    """
    Query model.
    """

    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class RepairOrderPageQueryModel(RepairOrderQueryModel):
    """
    Page query model.
    """

    page_num: int = Field(default=1, description='Current page')
    page_size: int = Field(default=10, description='Page size')


class RepairOrderSummaryQueryModel(BaseModel):
    """
    Repair summary query model.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    dimension: Literal['project', 'part'] = Field(description='Summary dimension')
    ids: str = Field(description='Comma separated ids')


class RepairOrderSummaryModel(BaseModel):
    """
    Repair summary model for project/part list pages.
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    entity_id: int = Field(description='Current entity id')
    total_count: int = Field(default=0, description='Total repair orders')
    active_count: int = Field(default=0, description='Current active abnormal count')
    pending_count: int = Field(default=0, description='Current pending repair count')
    draft_count: int = Field(default=0, description='Draft repair orders')
    pending_approval_count: int = Field(default=0, description='Pending approval repair orders')
    processing_count: int = Field(default=0, description='Processing repair orders')
    pending_acceptance_count: int = Field(default=0, description='Pending acceptance repair orders')
    completed_count: int = Field(default=0, description='Completed repair orders')
    closed_count: int = Field(default=0, description='Closed repair orders')


class DeleteRepairOrderModel(BaseModel):
    """
    Delete model.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='Repair order ids')
