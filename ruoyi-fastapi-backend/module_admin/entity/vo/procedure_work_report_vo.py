from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcedureWorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    report_type: str | None = Field(default=None, description='报工类型：start/progress/complete/pause')
    order_ref: str | None = Field(default=None, description='生产订单引用号')
    resource: str | None = Field(default=None, description='机台/资源')
    operator: str | None = Field(default=None, description='操作人员')
    report_time: datetime | None = Field(default=None, description='报工时间')
    plan_hours: float | None = Field(default=None, description='计划工时')
    actual_hours: float | None = Field(default=None, description='实际工时')
    setup_hours: float | None = Field(default=None, description='准备工时')
    progress: int | None = Field(default=None, description='完成进度')
    deviation: float | None = Field(default=None, description='工时偏差百分比')
    delay_start_time: datetime | None = Field(default=None, description='误工开始时间')
    delay_end_time: datetime | None = Field(default=None, description='误工结束时间')
    quality_result: str | None = Field(default=None, description='质量结果')
    part_margin_actual: float | None = Field(default=None, description='实际余量')
    material_hardness_actual: float | None = Field(default=None, description='实际硬度')
    image_urls: str | None = Field(default=None, description='现场图片')
    estimated_completion: datetime | None = Field(default=None, description='预计完成时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')


class ProcedureWorkReportListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_ref: str | None = Field(default=None, description='生产订单引用号')
    resource: str | None = Field(default=None, description='机台/资源')
    report_type: str | None = Field(default=None, description='报工类型')
    limit: int = Field(default=200, description='返回记录条数')


class ProcedureWorkReportOrderQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='工单搜索关键字')
    limit: int = Field(default=12, description='返回工单条数')


class ProcedureWorkReportSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    report_type: str = Field(default='complete', description='报工类型：start/progress/complete/pause')
    order_ref: str = Field(description='工单引用号')
    resource: str | None = Field(default=None, description='设备/资源')
    operator: str | None = Field(default=None, description='操作人员')
    actual_hours: float | None = Field(default=None, description='实际工时')
    setup_hours: float | None = Field(default=None, description='准备工时')
    progress: int | None = Field(default=100, description='完成进度')
    delay_start_time: datetime | None = Field(default=None, description='误工开始时间')
    delay_end_time: datetime | None = Field(default=None, description='误工结束时间')
    quality_result: str | None = Field(default=None, description='质量结果')
    part_margin_actual: float | None = Field(default=None, description='实际余量')
    material_hardness_actual: float | None = Field(default=None, description='实际硬度')
    image_urls: str | None = Field(default=None, description='现场图片')
    estimated_completion: datetime | None = Field(default=None, description='预计完成时间')
    remark: str | None = Field(default=None, description='备注')


class DeleteProcedureWorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的ID列表')
