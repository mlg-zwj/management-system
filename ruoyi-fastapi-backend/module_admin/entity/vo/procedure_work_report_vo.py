from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcedureWorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    report_type: str | None = Field(default=None, description='报工事件类型：start/progress/complete/pause')
    order_ref: str | None = Field(default=None, description='排产工序节点引用号')
    resource: str | None = Field(default=None, description='报工设备/资源')
    operator: str | None = Field(default=None, description='操作人员')
    report_time: datetime | None = Field(default=None, description='报工时间')
    plan_hours: float | None = Field(default=None, description='计划工时')
    actual_hours: float | None = Field(default=None, description='实际工时')
    setup_hours: float | None = Field(default=None, description='准备工时')
    actual_quantity: float | None = Field(default=None, description='本次完成数量')
    qualified_quantity: float | None = Field(default=None, description='本次合格数量')
    rework_quantity: float | None = Field(default=None, description='本次返修数量')
    scrap_quantity: float | None = Field(default=None, description='本次报废数量')
    progress: int | None = Field(default=None, description='当前进度百分比')
    deviation: float | None = Field(default=None, description='工时偏差百分比')
    delay_start_time: datetime | None = Field(default=None, description='开始时间')
    delay_end_time: datetime | None = Field(default=None, description='结束时间')
    quality_result: str | None = Field(default=None, description='质量结果')
    quality_disposition: str | None = Field(default=None, description='质量处置')
    quality_reason: str | None = Field(default=None, description='质量原因')
    part_margin_actual: float | None = Field(default=None, description='实际余量')
    material_hardness_actual: float | None = Field(default=None, description='实际硬度')
    image_urls: str | None = Field(default=None, description='现场图片')
    estimated_completion: datetime | None = Field(default=None, description='预计完成时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')

    operation_name: str | None = Field(default=None, description='排产工序名称')
    part_code: str | None = Field(default=None, description='零件编码')
    process_name: str | None = Field(default=None, description='工序名称')
    operationplan_status: str | None = Field(default=None, description='排产原始状态')
    operation_status: str | None = Field(default=None, description='工序业务状态')
    scheduled_resource: str | None = Field(default=None, description='排产资源')
    quantity: float | None = Field(default=None, description='任务数量')
    quantity_completed: float | None = Field(default=None, description='已完成数量')
    start_time: datetime | None = Field(default=None, description='计划开始时间')
    end_time: datetime | None = Field(default=None, description='计划结束时间')


class ProcedureWorkReportListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_ref: str | None = Field(default=None, description='工序节点引用号')
    resource: str | None = Field(default=None, description='设备/资源')
    report_type: str | None = Field(default=None, description='报工类型')
    limit: int = Field(default=200, description='返回记录条数')


class ProcedureWorkReportOrderQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='工序节点搜索关键字')
    limit: int = Field(default=12, description='返回工序节点条数')


class ProcedureWorkProgressQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='关键字')
    filter: str | None = Field(default='all', description='进度筛选')
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=20, description='每页条数')


class ProcedureWorkReportSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    report_type: str = Field(default='progress', description='报工事件类型：start/progress/complete/pause')
    order_ref: str = Field(description='排产工序节点引用号')
    resource: str | None = Field(default=None, description='设备/资源')
    operator: str | None = Field(default=None, description='操作人员')
    face_detail: str | None = Field(default=None, description='面别明细')
    actual_quantity: float | None = Field(default=None, description='实际完成量')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    rework_quantity: float | None = Field(default=None, description='返修数量')
    scrap_quantity: float | None = Field(default=None, description='报废数量')
    actual_hours: float | None = Field(default=None, description='实际工时')
    setup_hours: float | None = Field(default=None, description='准备工时')
    progress: int | None = Field(default=0, description='当前进度')
    delay_start_time: datetime | None = Field(default=None, description='开始时间')
    delay_end_time: datetime | None = Field(default=None, description='结束时间')
    quality_result: str | None = Field(default=None, description='质量结果')
    quality_disposition: str | None = Field(default=None, description='质量处置')
    quality_reason: str | None = Field(default=None, description='质量原因')
    part_margin_actual: float | None = Field(default=None, description='实际余量')
    material_hardness_actual: float | None = Field(default=None, description='实际硬度')
    image_urls: str | None = Field(default=None, description='现场图片')
    estimated_completion: datetime | None = Field(default=None, description='预计完成时间')
    remark: str | None = Field(default=None, description='备注')


class DeleteProcedureWorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的ID列表')
