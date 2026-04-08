from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_no: str | None = Field(default=None, description='工单号')
    schedule_id: int | None = Field(default=None, description='排产计划ID')
    schedule_no: str | None = Field(default=None, description='排产单号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    part_quantity: int | None = Field(default=None, description='零件数量')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    operation_sequence: int | None = Field(default=None, description='工序顺序')
    equipment_id: int | None = Field(default=None, description='分配设备ID')
    equipment_no: str | None = Field(default=None, description='设备编号')
    equipment_name: str | None = Field(default=None, description='设备名称')
    worker_id: int | None = Field(default=None, description='分配人员ID')
    worker_name: str | None = Field(default=None, description='分配人员姓名')
    plan_quantity: float | None = Field(default=None, description='计划数量')
    completed_quantity: float | None = Field(default=None, description='完成数量')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    unqualified_quantity: float | None = Field(default=None, description='不合格数量')
    status: int | None = Field(default=None, description='状态：0-待开工，1-进行中，2-已关闭，3-已完成，4-已取消')
    priority: int | None = Field(default=None, description='优先级')
    plan_start_time: datetime | None = Field(default=None, description='计划开始时间')
    plan_end_time: datetime | None = Field(default=None, description='计划结束时间')
    actual_start_time: datetime | None = Field(default=None, description='实际开始时间')
    actual_end_time: datetime | None = Field(default=None, description='实际结束时间')
    plan_hours: float | None = Field(default=None, description='计划工时')
    actual_hours: float | None = Field(default=None, description='实际工时')
    required_end_time: datetime | None = Field(default=None, description='要求完成时间')
    progress: int | None = Field(default=None, description='完成进度')
    source_type: str | None = Field(default=None, description='来源类型')
    schedule_status: int | None = Field(default=None, description='排产状态：0-待排产 1-已排产 2-排产失败')
    schedule_batch_no: str | None = Field(default=None, description='排产批次号')
    schedule_version: str | None = Field(default=None, description='排产版本号')
    conflict_flag: int | None = Field(default=None, description='冲突标记')
    conflict_reason: str | None = Field(default=None, description='排产冲突原因')
    schedule_feedback_time: datetime | None = Field(default=None, description='排产回写时间')
    bom_version: str | None = Field(default=None, description='BOM版本')
    abnormal_status: int | None = Field(default=None, description='异常状态')
    repair_order_id: int | None = Field(default=None, description='关联整修单ID')
    repair_order_no: str | None = Field(default=None, description='关联整修单号')
    design_change_impact_flag: int | None = Field(default=None, description='设变影响标记')
    design_change_impact_note: str | None = Field(default=None, description='设变影响说明')
    is_rework_order: int | None = Field(default=None, description='是否返工工单')
    parent_order_id: int | None = Field(default=None, description='来源工单ID')
    parent_order_no: str | None = Field(default=None, description='来源工单号')
    rework_order_count: int | None = Field(default=None, description='返工工单数量')
    rework_completed_quantity: float | None = Field(default=None, description='返工完成数量汇总')
    rework_qualified_quantity: float | None = Field(default=None, description='返工合格数量汇总')
    rework_unqualified_quantity: float | None = Field(default=None, description='返工不合格数量汇总')
    reschedule_request_status: int | None = Field(default=None, description='重排申请状态')
    reschedule_request_reason: str | None = Field(default=None, description='重排申请原因')
    reschedule_request_time: datetime | None = Field(default=None, description='重排申请时间')
    reschedule_processed_time: datetime | None = Field(default=None, description='重排申请处理时间')
    reschedule_processed_note: str | None = Field(default=None, description='重排申请处理说明')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class WorkOrderQueryModel(WorkOrderModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class WorkOrderPageQueryModel(WorkOrderQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteWorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')


class WorkOrderCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    part_id: int = Field(description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    part_quantity: int | None = Field(default=None, description='零件数量')
    completed_quantity: int | None = Field(default=None, description='零件已完成数量')
    remaining_quantity: int | None = Field(default=None, description='零件剩余数量')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    mold_id: int = Field(description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    mold_priority: int | None = Field(default=None, description='模具优先级')
    material_complete: int | None = Field(default=None, description='物料齐套')
    material_complete_date: datetime | None = Field(default=None, description='物料齐套日期')
    planned_end_time: datetime | None = Field(default=None, description='模具计划结束时间')
    operation_count: int | None = Field(default=None, description='工序数量')
    bom_version: str | None = Field(default=None, description='关联 BOM 编号')
    bom_count: int | None = Field(default=None, description='BOM 项数')
    shortage_item_count: int | None = Field(default=None, description='缺料项数')
    total_shortage_quantity: float | None = Field(default=None, description='总缺料数量')
    bom_scope: str | None = Field(default=None, description='BOM 命中范围：part/mold')
    bom_scope_label: str | None = Field(default=None, description='BOM 命中范围说明')
    selectable: bool | None = Field(default=None, description='是否可生成工单')
    block_code: str | None = Field(default=None, description='不可生成原因编码')
    block_reason: str | None = Field(default=None, description='不可生成原因')


class WorkOrderCandidateQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str | None = Field(default=None, description='模具编号')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')


class GenerateWorkOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    part_ids: list[int] = Field(default_factory=list, description='要生成工单的零件ID列表')


class ScheduleWritebackItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    schedule_id: int | None = Field(default=None, description='排产计划ID')
    schedule_no: str | None = Field(default=None, description='排产单号')
    schedule_batch_no: str | None = Field(default=None, description='排产批次号')
    schedule_version: str | None = Field(default=None, description='排产版本号')
    equipment_id: int | None = Field(default=None, description='设备ID')
    equipment_no: str | None = Field(default=None, description='设备编号')
    equipment_name: str | None = Field(default=None, description='设备名称')
    worker_id: int | None = Field(default=None, description='人员ID')
    worker_name: str | None = Field(default=None, description='人员姓名')
    plan_start_time: datetime | None = Field(default=None, description='计划开始时间')
    plan_end_time: datetime | None = Field(default=None, description='计划结束时间')
    priority: int | None = Field(default=None, description='优先级')
    remark: str | None = Field(default=None, description='备注')


class ScheduleWritebackModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    items: list[ScheduleWritebackItemModel] = Field(default_factory=list, description='排产回写项列表')


class ScheduleFailureItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    schedule_batch_no: str | None = Field(default=None, description='排产批次号')
    schedule_version: str | None = Field(default=None, description='排产版本号')
    conflict_reason: str = Field(description='冲突原因')
    remark: str | None = Field(default=None, description='备注')


class ScheduleFailureModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    items: list[ScheduleFailureItemModel] = Field(default_factory=list, description='排产失败回写项列表')


class WorkOrderAbnormalSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    abnormal_stage: int = Field(description='异常环节')
    abnormal_type: str | None = Field(default=None, description='异常类型')
    abnormal_desc: str = Field(description='异常描述')
    priority: int | None = Field(default=1, description='优先级')
    repair_level: int | None = Field(default=1, description='整修级别')
    responsible_dept_id: int | None = Field(default=None, description='责任部门ID')
    responsible_user_id: int | None = Field(default=None, description='责任人ID')
    remark: str | None = Field(default=None, description='备注')


class WorkOrderDesignImpactModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    impact_note: str | None = Field(default=None, description='影响说明')


class WorkOrderReworkCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='原工单ID')
    rework_reason: str = Field(description='返工原因')
    plan_quantity: float | None = Field(default=None, description='返工数量')
    remark: str | None = Field(default=None, description='备注')


class WorkOrderRescheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    request_reason: str = Field(description='重排申请原因')


class WorkOrderRescheduleHandleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='工单ID')
    processed_note: str | None = Field(default=None, description='处理说明')
    schedule_id: int | None = Field(default=None, description='排产计划ID')
    schedule_no: str | None = Field(default=None, description='排产单号')
    schedule_batch_no: str | None = Field(default=None, description='排产批次号')
    schedule_version: str | None = Field(default=None, description='排产版本号')
    equipment_id: int | None = Field(default=None, description='设备ID')
    equipment_no: str | None = Field(default=None, description='设备编号')
    equipment_name: str | None = Field(default=None, description='设备名称')
    worker_id: int | None = Field(default=None, description='人员ID')
    worker_name: str | None = Field(default=None, description='人员姓名')
    plan_start_time: datetime | None = Field(default=None, description='计划开始时间')
    plan_end_time: datetime | None = Field(default=None, description='计划结束时间')
