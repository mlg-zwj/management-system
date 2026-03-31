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
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    equipment_id: int | None = Field(default=None, description='分配设备ID')
    equipment_no: str | None = Field(default=None, description='设备编号')
    equipment_name: str | None = Field(default=None, description='设备名称')
    worker_id: int | None = Field(default=None, description='分配人员ID')
    worker_name: str | None = Field(default=None, description='分配人员姓名')
    plan_quantity: float | None = Field(default=None, description='计划数量')
    completed_quantity: float | None = Field(default=None, description='完成数量')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    unqualified_quantity: float | None = Field(default=None, description='不合格数量')
    status: int | None = Field(default=None, description='状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已取消')
    priority: int | None = Field(default=None, description='优先级')
    plan_start_time: datetime | None = Field(default=None, description='计划开始时间')
    plan_end_time: datetime | None = Field(default=None, description='计划结束时间')
    actual_start_time: datetime | None = Field(default=None, description='实际开始时间')
    actual_end_time: datetime | None = Field(default=None, description='实际结束时间')
    plan_hours: float | None = Field(default=None, description='计划工时')
    actual_hours: float | None = Field(default=None, description='实际工时')
    progress: int | None = Field(default=None, description='完成进度')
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
