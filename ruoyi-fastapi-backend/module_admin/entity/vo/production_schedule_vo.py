from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductionScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='主键')
    schedule_no: str | None = Field(default=None, description='排产单号')
    schedule_date: datetime | None = Field(default=None, description='排产日期')
    schedule_time: datetime | None = Field(default=None, description='排产时间点')
    status: str | None = Field(default='draft', description='状态')
    total_molds: int | None = Field(default=0, description='模具总数')
    total_hours: Decimal | None = Field(default=0, description='总工时')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class ProductionScheduleQueryModel(ProductionScheduleModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ProductionSchedulePageQueryModel(ProductionScheduleQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteProductionScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)
    ids: str = Field(description='需要删除的排产计划ID列表')


class ProductionScheduleDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='主键')
    schedule_id: int | None = Field(default=None, description='排产计划ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_name: str | None = Field(default=None, description='工序名称')
    equipment_id: int | None = Field(default=None, description='分配设备ID')
    equipment_name: str | None = Field(default=None, description='分配设备名称')
    priority: int | None = Field(default=0, description='优先级')
    planned_start_time: datetime | None = Field(default=None, description='计划开始时间')
    planned_end_time: datetime | None = Field(default=None, description='计划结束时间')
    actual_start_time: datetime | None = Field(default=None, description='实际开始时间')
    actual_end_time: datetime | None = Field(default=None, description='实际结束时间')
    status: str | None = Field(default='pending', description='状态')
    hours: Decimal | None = Field(default=None, description='工时')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class ProductionScheduleDetailQueryModel(ProductionScheduleDetailModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ProductionScheduleDetailPageQueryModel(ProductionScheduleDetailQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class MoldForScheduleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    project_id: int | None = Field(default=None, description='项目ID')
    project_name: str | None = Field(default=None, description='项目名称')
    material_complete: int | None = Field(default=0, description='物料齐套')
    material_complete_date: datetime | None = Field(default=None, description='物料齐套日期')
    priority: int | None = Field(default=0, description='优先级')
    planned_end_time: datetime | None = Field(default=None, description='预计完成时间')
    status: str | None = Field(default=None, description='状态')


class AutoScheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    mold_ids: list[int] | None = Field(default=None, description='要排产的模具ID列表')
    start_time: datetime | None = Field(default=None, description='排产开始时间')


class BackwardScheduleRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    mold_ids: list[int] | None = Field(default=None, description='要排产的模具ID列表')
    delivery_date: date | None = Field(default=None, description='交期')


class ScheduledTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    part_id: int = Field(description='零件ID')
    part_no: str = Field(description='零件编号')
    part_name: str = Field(description='零件名称')
    mold_id: int = Field(description='模具ID')
    mold_no: str = Field(description='模具编号')
    mold_name: str = Field(description='模具名称')
    operation_id: int = Field(description='工序ID')
    operation_no: str = Field(description='工序编号')
    operation_name: str = Field(description='工序名称')
    process_id: int = Field(description='工艺ID')
    process_name: str = Field(description='工艺名称')
    estimated_hours: Decimal = Field(description='预估工时')
    priority: int = Field(default=3, description='优先级')
    delivery_date: date | None = Field(default=None, description='交期')
    sequence: int = Field(default=0, description='工序顺序')
    planned_start_time: datetime | None = Field(default=None, description='计划开始时间')
    planned_end_time: datetime | None = Field(default=None, description='计划结束时间')
    assigned_equipment_id: int | None = Field(default=None, description='分配设备ID')
    assigned_equipment_name: str | None = Field(default=None, description='分配设备名称')


class ScheduleConflictModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    part_no: str | None = Field(default=None, description='零件编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    reason: str | None = Field(default=None, description='冲突原因')


class ScheduleResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    success: bool = Field(description='是否成功')
    tasks: list[ScheduledTaskModel] = Field(default_factory=list, description='排产任务列表')
    conflicts: list[ScheduleConflictModel] = Field(default_factory=list, description='冲突列表')
    message: str = Field(default='', description='消息')


class GanttTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    id: str = Field(description='任务ID')
    part_no: str = Field(description='零件编号')
    part_name: str = Field(description='零件名称')
    mold_no: str = Field(description='模具编号')
    operation_name: str = Field(description='工序名称')
    start: str | None = Field(default=None, description='开始时间')
    end: str | None = Field(default=None, description='结束时间')
    priority: int = Field(default=3, description='优先级')


class GanttEquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    name: str = Field(description='设备名称')
    tasks: list[GanttTaskModel] = Field(default_factory=list, description='任务列表')


class GanttDataModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    equipment: list[GanttEquipmentModel] = Field(default_factory=list, description='设备列表')
    total_tasks: int = Field(default=0, description='总任务数')
    start_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')
