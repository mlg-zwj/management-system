from datetime import datetime
from typing import Any
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionPreplanOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="ID")
    preplan_no: str | None = Field(default=None, description="Preplan order number")
    project_id: int | None = Field(default=None, description="Project ID")
    project_no: str | None = Field(default=None, description="Project number")
    mold_id: int | None = Field(default=None, description="Mold ID")
    mold_no: str | None = Field(default=None, description="Mold number")
    mold_name: str | None = Field(default=None, description="Mold name")
    part_id: int | None = Field(default=None, description="Part ID")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")
    quantity: float | None = Field(default=None, description="Planned quantity")
    process_id: int | None = Field(default=None, description="Process ID")
    process_name: str | None = Field(default=None, description="Process name")
    plan_hours: float | None = Field(default=None, description="Plan hours")
    reserve_hours: float | None = Field(default=None, description="Reserve hours")
    planned_due_time: datetime | None = Field(default=None, description="Planned due time")
    material_status: str | None = Field(default=None, description="Material status")
    material_eta: datetime | None = Field(default=None, description="Material ETA")
    material_arrival_at: datetime | None = Field(default=None, description="Material arrival time")
    status: str | None = Field(default=None, description="Preplan order status")
    converted_work_order_id: int | None = Field(default=None, description="Converted work order ID")
    converted_work_order_no: str | None = Field(default=None, description="Converted work order number")
    remote_demand_name: str | None = Field(default=None, description="Remote demand name")
    remote_sync_status: str | None = Field(default=None, description="Remote sync status")
    remote_sync_message: str | None = Field(default=None, description="Remote sync message")
    last_synced_at: datetime | None = Field(default=None, description="Last remote sync time")
    scheduling_session_id: str | None = Field(default=None, description="Scheduling preplan session ID")
    scheduling_session_code: str | None = Field(default=None, description="Scheduling preplan session code")
    scheduling_decision: str | None = Field(default=None, description="Scheduling decision")
    capacity_status: str | None = Field(default=None, description="Capacity decision status")
    outsource_decision_status: str | None = Field(default=None, description="Outsource decision status")
    outsource_suggestion_count: int | None = Field(default=None, description="Outsource suggestion count")
    mandatory_outsource_count: int | None = Field(default=None, description="Mandatory outsource count")
    promotable_task_count: int | None = Field(default=None, description="Promotable internal task count")
    scheduling_decision_summary: str | None = Field(default=None, description="Scheduling decision summary")
    scheduling_decision_payload: str | None = Field(default=None, description="Scheduling decision payload")
    scheduling_decision_at: datetime | None = Field(default=None, description="Scheduling decision time")
    operation_details: list[dict[str, Any]] = Field(default_factory=list, description="Operation decision details")
    discard_reason: str | None = Field(default=None, description="Discard reason")
    remark: str | None = Field(default=None, description="Remark")
    created_by: int | None = Field(default=None, description="Created by")
    updated_by: int | None = Field(default=None, description="Updated by")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")
    is_deleted: int | None = Field(default=None, description="Soft delete flag")


class ProductionPreplanOrderQueryModel(ProductionPreplanOrderModel):
    begin_time: str | None = Field(default=None, description="Begin time")
    end_time: str | None = Field(default=None, description="End time")


class ProductionPreplanOrderPageQueryModel(ProductionPreplanOrderQueryModel):
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class ProductionPreplanCandidateQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description="Keyword")
    project_no: str | None = Field(default=None, description="Project number")
    mold_no: str | None = Field(default=None, description="Mold number")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")


class ProductionPreplanCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    project_id: int | None = Field(default=None, description="Project ID")
    project_no: str | None = Field(default=None, description="Project number")
    mold_id: int | None = Field(default=None, description="Mold ID")
    mold_no: str | None = Field(default=None, description="Mold number")
    mold_name: str | None = Field(default=None, description="Mold name")
    mold_priority: int | None = Field(default=None, description="Mold priority")
    part_id: int = Field(description="Part ID")
    part_no: str | None = Field(default=None, description="Part number")
    part_name: str | None = Field(default=None, description="Part name")
    quantity: float | None = Field(default=None, description="Part quantity")
    process_id: int | None = Field(default=None, description="Process ID")
    process_name: str | None = Field(default=None, description="Process name")
    process_route_text: str | None = Field(default=None, description="Process route detail text")
    operation_count: int = Field(default=0, description="Operation count")
    plan_hours: float = Field(default=0, description="Plan hours")
    reserve_hours: float = Field(default=0, description="Reserve hours")
    material_status: str = Field(default="pending_material", description="Material status")
    open_preplan_count: int = Field(default=0, description="Open preplan order count")
    formal_work_order_count: int = Field(default=0, description="Formal work order count")
    selectable: bool = Field(default=False, description="Selectable")
    block_code: str | None = Field(default=None, description="Block code")
    block_reason: str | None = Field(default=None, description="Block reason")


class GenerateProductionPreplanTargetModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    target_type: Literal["project", "mold", "part"] = Field(description="Generate target type")
    project_no: str | None = Field(default=None, description="Project number")
    mold_id: int | None = Field(default=None, description="Mold ID")
    part_id: int | None = Field(default=None, description="Part ID")


class GenerateProductionPreplanOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    part_ids: list[int] = Field(default_factory=list, description="Selected part IDs")
    targets: list[GenerateProductionPreplanTargetModel] = Field(default_factory=list, description="Generate targets")
    candidate_query: ProductionPreplanCandidateQueryModel | None = Field(default=None, description="Candidate filters")
    planned_due_time: datetime | None = Field(default=None, description="Planned due time")
    material_eta: datetime | None = Field(default=None, description="Material ETA")
    force: bool = Field(default=False, description="Force generate when open preplan exists")
    auto_sync: bool = Field(default=False, description="Sync after generate")
    remark: str | None = Field(default=None, description="Remark")


class ProductionPreplanOrderSyncModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: list[int] = Field(default_factory=list, description="Preplan order IDs")


class ProductionPreplanOrderDiscardModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reason: str | None = Field(default=None, description="Discard reason")


class ProductionPreplanSchedulingDecisionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    preplan_no: str | None = Field(default=None, description="ERP preplan order number")
    preplan_nos: list[str] = Field(default_factory=list, description="ERP preplan order numbers")
    remote_demand_name: str | None = Field(default=None, description="Remote demand name")
    preplan_session_id: str | int | None = Field(default=None, description="Scheduling preplan session ID")
    preplan_session_code: str | None = Field(default=None, description="Scheduling preplan session code")
    decision: str | None = Field(default=None, description="Scheduling decision")
    capacity_status: str | None = Field(default=None, description="Capacity status")
    has_outsource: bool | None = Field(default=None, description="Whether outsource is needed")
    mandatory_outsource: bool | None = Field(default=None, description="Whether mandatory outsource exists")
    outsource_suggestion_count: int | None = Field(default=None, description="Outsource suggestion count")
    mandatory_outsource_count: int | None = Field(default=None, description="Mandatory outsource count")
    promotable_task_count: int | None = Field(default=None, description="Promotable internal task count")
    summary: str | None = Field(default=None, description="Decision summary")
    blocked_reason: str | None = Field(default=None, description="Blocking reason")
    payload: dict[str, Any] | None = Field(default=None, description="Decision payload")
