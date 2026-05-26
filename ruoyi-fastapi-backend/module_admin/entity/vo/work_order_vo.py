from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="ID")
    order_no: str | None = Field(default=None, description="Work order number")
    project_no: str | None = Field(default=None, description="Project number")
    schedule_id: int | None = Field(default=None, description="Schedule ID")
    schedule_no: str | None = Field(default=None, description="Schedule number")
    mold_id: int | None = Field(default=None, description="Mold ID")
    mold_no: str | None = Field(default=None, description="Mold number")
    mold_name: str | None = Field(default=None, description="Mold name")
    mold_type: str | None = Field(default=None, description="Mold type")
    part_id: int | None = Field(default=None, description="Part ID")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")
    part_quantity: int | None = Field(default=None, description="Part quantity")
    process_id: int | None = Field(default=None, description="Process ID")
    process_name: str | None = Field(default=None, description="Process name")
    operation_id: int | None = Field(default=None, description="Operation ID")
    operation_no: str | None = Field(default=None, description="Operation number")
    operation_name: str | None = Field(default=None, description="Operation name")
    operation_sequence: int | None = Field(default=None, description="Operation sequence")
    plan_quantity: float | None = Field(default=None, description="Planned quantity")
    completed_quantity: float | None = Field(default=None, description="Completed quantity")
    qualified_quantity: float | None = Field(default=None, description="Qualified quantity")
    unqualified_quantity: float | None = Field(default=None, description="Unqualified quantity")
    status: int | None = Field(default=None, description="执行状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已关闭，5-待质检")
    priority: int | None = Field(default=None, description="Priority")
    plan_start_time: datetime | None = Field(default=None, description="Planned start time")
    plan_end_time: datetime | None = Field(default=None, description="Planned end time")
    latest_expected_date: datetime | None = Field(default=None, description="Latest expected arrival date")
    in_transit_quantity: float | None = Field(default=None, description="In-transit quantity")
    actual_start_time: datetime | None = Field(default=None, description="Actual start time")
    actual_end_time: datetime | None = Field(default=None, description="Actual end time")
    plan_hours: float | None = Field(default=None, description="Planned processing hours")
    reserve_hours: float | None = Field(default=None, description="Reserve hours")
    actual_hours: float | None = Field(default=None, description="Actual hours")
    required_end_time: datetime | None = Field(default=None, description="Required end time")
    progress: int | None = Field(default=None, description="Progress")
    source_type: str | None = Field(default=None, description="Source type")
    schedule_status: int | None = Field(default=None, description="排产协同状态（兼容字段）")
    conflict_flag: int | None = Field(default=None, description="Conflict flag")
    conflict_reason: str | None = Field(default=None, description="Conflict reason")
    schedule_feedback_time: datetime | None = Field(default=None, description="Schedule feedback time")
    bom_version: str | None = Field(default=None, description="BOM version")
    abnormal_status: int | None = Field(default=None, description="Abnormal status")
    repair_order_id: int | None = Field(default=None, description="Repair order ID")
    repair_order_no: str | None = Field(default=None, description="Repair order number")
    design_change_impact_flag: int | None = Field(default=None, description="Design change impact flag")
    design_change_impact_note: str | None = Field(default=None, description="Design change impact note")
    is_rework_order: int | None = Field(default=None, description="Is rework order")
    parent_order_id: int | None = Field(default=None, description="Parent order ID")
    parent_order_no: str | None = Field(default=None, description="Parent order number")
    rework_order_count: int | None = Field(default=None, description="Rework order count")
    rework_completed_quantity: float | None = Field(default=None, description="Rework completed quantity")
    rework_qualified_quantity: float | None = Field(default=None, description="Rework qualified quantity")
    rework_unqualified_quantity: float | None = Field(default=None, description="Rework unqualified quantity")
    reschedule_request_status: int | None = Field(default=None, description="Reschedule request status")
    reschedule_request_reason: str | None = Field(default=None, description="Reschedule request reason")
    reschedule_request_time: datetime | None = Field(default=None, description="Reschedule request time")
    reschedule_processed_time: datetime | None = Field(default=None, description="Reschedule processed time")
    reschedule_processed_note: str | None = Field(default=None, description="Reschedule processed note")
    remark: str | None = Field(default=None, description="Remark")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=None, description="Soft delete flag")
    created_by: int | None = Field(default=None, description="Created by")
    updated_by: int | None = Field(default=None, description="Updated by")


class WorkOrderQueryModel(WorkOrderModel):
    begin_time: str | None = Field(default=None, description="Begin time")
    end_time: str | None = Field(default=None, description="End time")


class WorkOrderPageQueryModel(WorkOrderQueryModel):
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class DeleteWorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description="Comma-separated IDs")


class WorkOrderCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    part_id: int = Field(description="Part ID")
    project_no: str | None = Field(default=None, description="Project number")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")
    part_quantity: int | None = Field(default=None, description="Part quantity")
    completed_quantity: int | None = Field(default=None, description="Completed quantity")
    remaining_quantity: int | None = Field(default=None, description="Remaining quantity")
    work_order_count: int | None = Field(default=None, description="Existing work order count")
    process_id: int | None = Field(default=None, description="Process ID")
    process_name: str | None = Field(default=None, description="Process name")
    mold_id: int = Field(description="Mold ID")
    mold_no: str | None = Field(default=None, description="Mold number")
    mold_name: str | None = Field(default=None, description="Mold name")
    mold_priority: int | None = Field(default=None, description="Mold priority")
    material_complete: int | None = Field(default=None, description="Material complete flag")
    material_complete_date: datetime | None = Field(default=None, description="Material complete date")
    planned_end_time: datetime | None = Field(default=None, description="Planned end time")
    operation_count: int | None = Field(default=None, description="Operation count")
    bom_version: str | None = Field(default=None, description="BOM version")
    bom_count: int | None = Field(default=None, description="BOM count")
    shortage_item_count: int | None = Field(default=None, description="Shortage item count")
    total_shortage_quantity: float | None = Field(default=None, description="Total shortage quantity")
    bom_scope: str | None = Field(default=None, description="BOM scope")
    bom_scope_label: str | None = Field(default=None, description="BOM scope label")
    shared_group_key: str | None = Field(default=None, description="Shared material group key")
    shared_group_code: str | None = Field(default=None, description="Shared material group code")
    shared_group_role: str | None = Field(default=None, description="Shared material group role")
    shared_board_part_id: int | None = Field(default=None, description="Shared board part ID")
    shared_board_part_code: str | None = Field(default=None, description="Shared board part code")
    shared_board_part_name: str | None = Field(default=None, description="Shared board part name")
    in_transit_quantity: float | None = Field(default=None, description="In-transit quantity")
    latest_expected_date: datetime | None = Field(default=None, description="Latest expected arrival date")
    nc_program_status: str | None = Field(default=None, description="NC program status")
    nc_program_status_label: str | None = Field(default=None, description="NC program status label")
    nc_program_verified_at: datetime | None = Field(default=None, description="NC program verified at")
    nc_program_check_message: str | None = Field(default=None, description="NC program check message")
    selectable: bool | None = Field(default=None, description="Selectable")
    block_code: str | None = Field(default=None, description="Block code")
    block_reason: str | None = Field(default=None, description="Block reason")
    simulated_plan_quantity: int | None = Field(default=None, description="Simulated generatable quantity")
    simulated_selectable: bool | None = Field(default=None, description="Simulated selectable")
    simulated_block_reason: str | None = Field(default=None, description="Simulated block reason")


class WorkOrderCandidateQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str | None = Field(default=None, description="Mold number")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")


class GenerateWorkOrderTargetModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    target_type: Literal['project', 'mold', 'part'] = Field(description="Generate target type")
    project_no: str | None = Field(default=None, description="Project number")
    mold_id: int | None = Field(default=None, description="Mold ID")
    part_id: int | None = Field(default=None, description="Part ID")


class GenerateWorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    part_ids: list[int] = Field(default_factory=list, description="Selected part IDs")
    targets: list[GenerateWorkOrderTargetModel] = Field(default_factory=list, description="Generate targets")
    candidate_query: WorkOrderCandidateQueryModel | None = Field(default=None, description="Candidate filters")
    ignore_open_order_ids: list[int] = Field(default_factory=list, description="Open work order IDs to ignore internally")
    ignore_shared_group_keys: list[str] = Field(default_factory=list, description="Shared work-order group keys to ignore internally")


class ScheduleWritebackItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    schedule_id: int | None = Field(default=None, description="Schedule ID")
    schedule_no: str | None = Field(default=None, description="Schedule number")
    plan_start_time: datetime | None = Field(default=None, description="Planned start time")
    plan_end_time: datetime | None = Field(default=None, description="Planned end time")
    priority: int | None = Field(default=None, description="Priority")
    remark: str | None = Field(default=None, description="Remark")


class ScheduleWritebackModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    items: list[ScheduleWritebackItemModel] = Field(default_factory=list, description="Writeback items")


class ScheduleFailureItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    conflict_reason: str = Field(description="Conflict reason")
    remark: str | None = Field(default=None, description="Remark")


class ScheduleFailureModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    items: list[ScheduleFailureItemModel] = Field(default_factory=list, description="Failure items")


class WorkOrderAbnormalSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    abnormal_stage: int = Field(description="Abnormal stage")
    abnormal_type: str | None = Field(default=None, description="Abnormal type")
    abnormal_desc: str = Field(description="Abnormal description")
    priority: int | None = Field(default=1, description="Priority")
    repair_level: int | None = Field(default=1, description="Repair level")
    responsible_dept_id: int | None = Field(default=None, description="Responsible department ID")
    responsible_user_id: int | None = Field(default=None, description="Responsible user ID")
    remark: str | None = Field(default=None, description="Remark")


class WorkOrderDesignImpactModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    impact_note: str | None = Field(default=None, description="Impact note")


class WorkOrderReworkCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Source work order ID")
    rework_reason: str = Field(description="Rework reason")
    plan_quantity: float | None = Field(default=None, description="Planned quantity")
    remark: str | None = Field(default=None, description="Remark")


class WorkOrderRescheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    request_reason: str | None = Field(default=None, description="Request reason")


class WorkOrderRescheduleHandleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description="Work order ID")
    processed_note: str | None = Field(default=None, description="Processed note")
    schedule_id: int | None = Field(default=None, description="Schedule ID")
    schedule_no: str | None = Field(default=None, description="Schedule number")
    plan_start_time: datetime | None = Field(default=None, description="Planned start time")
    plan_end_time: datetime | None = Field(default=None, description="Planned end time")


class WorkOrderMaterialActionItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reservation_id: int = Field(description='Reservation ID')
    quantity: float = Field(description='Action quantity')
    remark: str | None = Field(default=None, description='Action remark')


class WorkOrderMaterialActionSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Work order ID')
    action_type: Literal['issue', 'return', 'supplement', 'loss'] = Field(description='Material action type')
    remark: str | None = Field(default=None, description='Header remark')
    items: list[WorkOrderMaterialActionItemModel] = Field(default_factory=list, description='Action items')


class WorkOrderArchiveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='Work order ID')
    archive_reason: str | None = Field(default=None, description='Archive reason')
