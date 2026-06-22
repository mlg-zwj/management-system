from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="Primary key")
    request_id: int | None = Field(default=None, description="Purchase request ID")
    order_no: str | None = Field(default=None, description="Display order number")
    request_no: str | None = Field(default=None, description="Purchase request number")
    mold_no: str | None = Field(default=None, description="Mold number")
    type_label: str | None = Field(default=None, description="Type label")
    item_count: int | None = Field(default=None, description="Item count")
    source_type: str | None = Field(default=None, description="Source type")
    source_label: str | None = Field(default=None, description="Source label")
    status_label: str | None = Field(default=None, description="Status label")
    approval_status: str | None = Field(default=None, description="Approval status")
    current_stage_code: str | None = Field(default=None, description="Current stage code")
    can_design_approve: bool = Field(default=False, description="Whether design supervisor can confirm")
    purchase_order_count: int | None = Field(default=None, description="Purchase order count")
    total_amount: float | None = Field(default=None, description="Total amount")
    amount_display: str | None = Field(default=None, description="Display amount")
    created_at: datetime | None = Field(default=None, description="Created at")


class DesignOrderStageNodeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    code: str = Field(description="Stage code")
    label: str = Field(description="Stage label")
    step: int = Field(description="Stage order number")
    status: str = Field(description="Stage status: completed/current/pending")
    finished_at: datetime | None = Field(default=None, description="Finished time")
    hint: str | None = Field(default=None, description="Display hint")


class DesignOrderSummaryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    completed_count: int = Field(default=0, description="Completed item count")
    tracking_count: int = Field(default=0, description="Tracking item count")
    arrived_count: int = Field(default=0, description="Arrived item count")
    pending_order_count: int = Field(default=0, description="Pending order item count")
    total_count: int = Field(default=0, description="Total item count")


class DesignOrderItemDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int | None = Field(default=None, description="Detail ID")
    seq: int = Field(default=0, description="Row sequence")
    material_no: str | None = Field(default=None, description="Material no")
    material_name: str | None = Field(default=None, description="Material name")
    material_mark: str | None = Field(default=None, description="Material mark")
    specification: str | None = Field(default=None, description="Specification")
    material_category: str | None = Field(default=None, description="Material category")
    length: float | None = Field(default=None, description="Length mm")
    width: float | None = Field(default=None, description="Width mm")
    height: float | None = Field(default=None, description="Height mm")
    quantity: float | None = Field(default=None, description="Quantity")
    status_label: str | None = Field(default=None, description="Unified item status label")
    supplier_name: str | None = Field(default=None, description="Supplier name")
    editable: bool = Field(default=False, description="Whether this item can be edited directly")
    edit_blocked_reason: str | None = Field(default=None, description="Why direct edit is blocked")
    modify_reason: str | None = Field(default=None, description="Latest modify reason")
    request_stage_code: str | None = Field(default=None, description="Request stage code")
    scrap_match_available: bool = Field(default=False, description="Whether scrap inventory can satisfy this item")
    scrap_match_summary: str | None = Field(default=None, description="Scrap match summary")
    scrap_match_candidates: list[dict] = Field(default_factory=list, description="Scrap match candidates")
    scrap_decision_id: int | None = Field(default=None, description="Idle decision id")
    scrap_decision: str | None = Field(default=None, description="Idle decision")
    scrap_decision_status: str | None = Field(default=None, description="Idle decision status")
    scrap_decision_label: str | None = Field(default=None, description="Idle decision label")
    scrap_inventory_id: int | None = Field(default=None, description="Selected idle inventory id")
    scrap_inventory_no: str | None = Field(default=None, description="Selected idle inventory no")
    scrap_inventory_name: str | None = Field(default=None, description="Selected idle inventory name")
    scrap_inventory_specification: str | None = Field(
        default=None, description="Selected idle inventory specification"
    )
    scrap_reserved_quantity: float | None = Field(default=None, description="Reserved idle quantity")
    purchase_quantity_after_deduction: float | None = Field(
        default=None, description="Purchase quantity after idle deduction"
    )
    is_draft_item: bool = Field(default=False, description="Whether this item is still in design draft")


class DesignOrderItemUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_mark: str | None = Field(default=None, description="Material mark")
    specification: str | None = Field(default=None, description="Specification")
    modify_reason: str = Field(description="Modify reason")


class DesignOrderItemScrapDecisionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    decision: str = Field(description="use/partial/skip")
    scrap_inventory_id: int | None = Field(default=None, description="Selected idle inventory id")
    used_quantity: float | None = Field(default=None, description="Reserved idle quantity")
    match_note: str | None = Field(default=None, description="Match note")


class DesignOrderRejectModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    comment: str | None = Field(default=None, description="Reject comment")


class DesignOrderDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    request_id: int = Field(description="Purchase request ID")
    order_no: str | None = Field(default=None, description="Display order number")
    mold_no: str | None = Field(default=None, description="Mold number")
    type_label: str | None = Field(default=None, description="Type label")
    source_label: str | None = Field(default=None, description="Source label")
    current_status_label: str | None = Field(default=None, description="Current status label")
    current_stage_code: str | None = Field(default=None, description="Current stage code")
    current_stage_label: str | None = Field(default=None, description="Current stage label")
    approval_status: str | None = Field(default=None, description="Purchase approval status")
    can_design_approve: bool = Field(default=False, description="Whether design supervisor can confirm")
    converted_request_id: int | None = Field(default=None, description="Converted purchase request ID")
    converted_request_no: str | None = Field(default=None, description="Converted purchase request no")
    abnormal_flag: bool = Field(default=False, description="Whether abnormal")
    abnormal_reason: str | None = Field(default=None, description="Abnormal reason")
    created_at: datetime | None = Field(default=None, description="Created at")
    nodes: list[DesignOrderStageNodeModel] = Field(default_factory=list, description="Unified stage nodes")
    summary: DesignOrderSummaryModel = Field(default_factory=DesignOrderSummaryModel, description="Status summary")
    items: list[DesignOrderItemDetailModel] = Field(default_factory=list, description="Detail items")


class DesignOrderPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description="Keyword for order number or mold number")
    status: str | None = Field(default=None, description="Status filter")
    design_todo_only: bool = Field(default=False, description="Only design supervisor pending approvals")
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=20, description="Page size")
