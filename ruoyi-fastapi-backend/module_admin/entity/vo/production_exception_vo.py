from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionExceptionMachineFaultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Machine fault detail ID')
    exception_id: int | None = Field(default=None, description='Production exception ID')
    resource_id: str | None = Field(default=None, description='Resource ID')
    resource_name: str | None = Field(default=None, description='Resource name')
    fault_start_time: datetime | None = Field(default=None, description='Fault start time')
    fault_end_time: datetime | None = Field(default=None, description='Fault end time')
    downtime_minutes: int | None = Field(default=None, description='Downtime minutes')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created at')
    updated_at: datetime | None = Field(default=None, description='Updated at')


class ProductionExceptionMachineFaultSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    resource_id: str = Field(description='Resource ID')
    fault_start_time: datetime = Field(description='Fault start time')
    fault_end_time: datetime = Field(description='Fault end time')
    remark: str | None = Field(default=None, description='Remark')


class ProductionExceptionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    type: str | None = Field(default=None, description='Exception type')
    level: str | None = Field(default=None, description='Severity level')
    work_order_id: int | None = Field(default=None, description='Work order ID')
    work_id: str | None = Field(default=None, description='Work order no')
    part_id: str | None = Field(default=None, description='Part no')
    part_no: str | None = Field(default=None, description='Part no')
    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    drawing_no: str | None = Field(default=None, description='Drawing no')
    drawing_version: str | None = Field(default=None, description='Drawing version')
    source_type: str | None = Field(default=None, description='Unified source type')
    source_module: str | None = Field(default=None, description='Source module')
    related_doc_type: str | None = Field(default=None, description='Related document type')
    related_doc_no: str | None = Field(default=None, description='Related document no')
    related_doc_id: int | None = Field(default=None, description='Related document ID')
    related_doc_line_id: int | None = Field(default=None, description='Related document line ID')
    affected_qty: float | None = Field(default=None, description='Affected quantity')
    unit: str | None = Field(default=None, description='Unit')
    batch_no: str | None = Field(default=None, description='Batch no')
    object_type: str | None = Field(default=None, description='Object type')
    object_no: str | None = Field(default=None, description='Object no')
    owner_dept: str | None = Field(default=None, description='Owner department')
    owner_user: str | None = Field(default=None, description='Owner user')
    sub_status: str | None = Field(default=None, description='Business sub status')
    need_repair: int | None = Field(default=None, description='Need repair order')
    need_remold: int | None = Field(default=None, description='Need remold')
    need_plan: int | None = Field(default=None, description='Need scheduling')
    repair_order_id: int | None = Field(default=None, description='Repair order id')
    affected_resource: str | None = Field(default=None, description='Affected resource')
    description: str | None = Field(default=None, description='Description')
    est_hours: float | None = Field(default=None, description='Estimated hours')
    handle_type: str | None = Field(default=None, description='Handle type')
    status: str | None = Field(default=None, description='Status')
    handler: str | None = Field(default=None, description='Handler')
    resolution: str | None = Field(default=None, description='Resolution')
    attachments: str | None = Field(default=None, description='Exception attachments')
    created_at: datetime | None = Field(default=None, description='Created at')
    closed_at: datetime | None = Field(default=None, description='Closed at')
    source: str | None = Field(default=None, description='Source')
    created_by: int | None = Field(default=None, description='Reporter user ID')
    lastmodified: datetime | None = Field(default=None, description='Last modified')
    machine_fault_detail: ProductionExceptionMachineFaultModel | None = Field(default=None, description='Machine fault detail')


class ProductionExceptionListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description='Keyword')
    type: str | None = Field(default=None, description='Exception type')
    level: str | None = Field(default=None, description='Severity level')
    status: str | None = Field(default=None, description='Status')
    source_type: str | None = Field(default=None, description='Unified source type')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    active_only: int = Field(default=0, description='Only active rows')
    limit: int = Field(default=200, description='Row limit')


class ProductionExceptionSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    type: str = Field(description='Exception type')
    level: str = Field(default='normal', description='Severity level')
    work_order_id: int | None = Field(default=None, description='Work order ID')
    work_id: str | None = Field(default=None, description='Work order no')
    part_id: str | None = Field(default=None, description='Part no')
    part_no: str | None = Field(default=None, description='Part no')
    affected_resource: str | None = Field(default=None, description='Affected resource')
    description: str = Field(description='Description')
    est_hours: float | None = Field(default=None, description='Estimated hours')
    handle_type: str | None = Field(default='manual_followup', description='Handle type')
    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    drawing_no: str | None = Field(default=None, description='Drawing no')
    drawing_version: str | None = Field(default=None, description='Drawing version')
    source_type: str | None = Field(default=None, description='Unified source type')
    source_module: str | None = Field(default=None, description='Source module')
    related_doc_type: str | None = Field(default=None, description='Related document type')
    related_doc_no: str | None = Field(default=None, description='Related document no')
    related_doc_id: int | None = Field(default=None, description='Related document ID')
    related_doc_line_id: int | None = Field(default=None, description='Related document line ID')
    affected_qty: float | None = Field(default=None, description='Affected quantity')
    unit: str | None = Field(default=None, description='Unit')
    batch_no: str | None = Field(default=None, description='Batch no')
    object_type: str | None = Field(default=None, description='Object type')
    object_no: str | None = Field(default=None, description='Object no')
    owner_dept: str | None = Field(default=None, description='Owner department')
    owner_user: str | None = Field(default=None, description='Owner user')
    sub_status: str | None = Field(default=None, description='Business sub status')
    need_repair: int | None = Field(default=None, description='Need repair order')
    need_remold: int | None = Field(default=None, description='Need remold')
    need_plan: int | None = Field(default=None, description='Need scheduling')
    machine_fault_detail: ProductionExceptionMachineFaultSaveModel | None = Field(default=None, description='Machine fault detail')
    attachments: str | None = Field(default=None, description='Exception attachments')


class ExceptionCenterQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    keyword: str | None = Field(default=None, description='Keyword')
    source_type: str | None = Field(default=None, description='Unified source type')
    status: str | None = Field(default=None, description='Status')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    need_repair: int | None = Field(default=None, description='Need repair order')
    need_plan: int | None = Field(default=None, description='Need scheduling')
    limit: int = Field(default=200, description='Row limit')


class PartStateQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')


class ProductionExceptionSourceLineQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_type: str | None = Field(default=None, description='Exception source type')
    source_module: str | None = Field(default=None, description='Source module')
    related_doc_type: str | None = Field(default=None, description='Related document type')
    related_doc_no: str | None = Field(default=None, description='Related document no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    limit: int = Field(default=50, description='Row limit')


class ProductionExceptionTraceQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    exception_id: int | None = Field(default=None, description='Exception id')
    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    source_type: str | None = Field(default=None, description='Source type')
    keyword: str | None = Field(default=None, description='Keyword')
    limit: int = Field(default=100, description='Row limit')


class ProductionExceptionCreateRepairModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    abnormal_stage: int | None = Field(default=None, description='Repair abnormal stage')
    abnormal_type: str | None = Field(default=None, description='Repair abnormal type')
    priority: int | None = Field(default=None, description='Repair priority')
    repair_level: int | None = Field(default=None, description='Repair level')
    responsible_dept_id: int | None = Field(default=None, description='Responsible dept id')
    responsible_user_id: int | None = Field(default=None, description='Responsible user id')
    remark: str | None = Field(default=None, description='Remark')


class PartStateSnapshotModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    part_no: str | None = Field(default=None, description='Part no')
    drawing_no: str | None = Field(default=None, description='Drawing no')
    drawing_version: str | None = Field(default=None, description='Drawing version')
    current_main_status: str | None = Field(default=None, description='Current main status')
    current_business_stage: str | None = Field(default=None, description='Current business stage')
    current_exception_status: str | None = Field(default=None, description='Current exception status')
    current_owner_dept: str | None = Field(default=None, description='Current owner department')
    last_related_doc_type: str | None = Field(default=None, description='Last related doc type')
    last_related_doc_no: str | None = Field(default=None, description='Last related doc no')
    last_exception_id: int | None = Field(default=None, description='Last exception id')
    repair_order_id: int | None = Field(default=None, description='Repair order id')
    repair_order_no: str | None = Field(default=None, description='Repair order no')
    work_order_id: int | None = Field(default=None, description='Work order id')
    work_order_no: str | None = Field(default=None, description='Work order no')
    work_order_status: int | None = Field(default=None, description='Work order status')
    abnormal_status: int | None = Field(default=None, description='Abnormal status')
    nc_program_status_label: str | None = Field(default=None, description='NC program status label')
    latest_purchase_status: str | None = Field(default=None, description='Latest purchase status')
    latest_delivery_no: str | None = Field(default=None, description='Latest delivery no')
    latest_delivery_arrival_status: str | None = Field(default=None, description='Latest delivery arrival status')
    latest_supplier_name: str | None = Field(default=None, description='Latest supplier name')
    history: list[dict] = Field(default_factory=list, description='History')
    related_docs: list[dict] = Field(default_factory=list, description='Related docs')
    exception_hits: list[dict] = Field(default_factory=list, description='Exception hits')
    agent_suggestions: list[dict] = Field(default_factory=list, description='Agent suggestions')


class ProductionExceptionActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='Exception ID')
    action: str = Field(description='Action: edit/process/progress/close')
    handler: str | None = Field(default=None, description='Handler')
    resolution: str | None = Field(default=None, description='Resolution')
    type: str | None = Field(default=None, description='Exception type')
    level: str | None = Field(default=None, description='Severity level')
    work_order_id: int | None = Field(default=None, description='Work order ID')
    work_id: str | None = Field(default=None, description='Work order no')
    part_id: str | None = Field(default=None, description='Part no')
    part_no: str | None = Field(default=None, description='Part no')
    affected_resource: str | None = Field(default=None, description='Affected resource')
    description: str | None = Field(default=None, description='Description')
    est_hours: float | None = Field(default=None, description='Estimated hours')
    handle_type: str | None = Field(default=None, description='Handle type')
    project_no: str | None = Field(default=None, description='Project no')
    mold_no: str | None = Field(default=None, description='Mold no')
    drawing_no: str | None = Field(default=None, description='Drawing no')
    drawing_version: str | None = Field(default=None, description='Drawing version')
    source_type: str | None = Field(default=None, description='Unified source type')
    source_module: str | None = Field(default=None, description='Source module')
    related_doc_type: str | None = Field(default=None, description='Related document type')
    related_doc_no: str | None = Field(default=None, description='Related document no')
    related_doc_id: int | None = Field(default=None, description='Related document ID')
    related_doc_line_id: int | None = Field(default=None, description='Related document line ID')
    affected_qty: float | None = Field(default=None, description='Affected quantity')
    unit: str | None = Field(default=None, description='Unit')
    batch_no: str | None = Field(default=None, description='Batch no')
    object_type: str | None = Field(default=None, description='Object type')
    object_no: str | None = Field(default=None, description='Object no')
    owner_dept: str | None = Field(default=None, description='Owner department')
    owner_user: str | None = Field(default=None, description='Owner user')
    sub_status: str | None = Field(default=None, description='Business sub status')
    need_repair: int | None = Field(default=None, description='Need repair order')
    need_remold: int | None = Field(default=None, description='Need remold')
    need_plan: int | None = Field(default=None, description='Need scheduling')
    machine_fault_detail: ProductionExceptionMachineFaultSaveModel | None = Field(default=None, description='Machine fault detail')
    attachments: str | None = Field(default=None, description='Exception attachments')
