from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_id: int | None = Field(default=None, description='工单ID')
    order_no: str | None = Field(default=None, description='工单号')
    worker_id: int | None = Field(default=None, description='报工人ID')
    worker_name: str | None = Field(default=None, description='报工人姓名')
    report_type: int | None = Field(default=None, description='报工类型：1-开工，2-报工，3-完工，4-已关闭')
    report_quantity: float | None = Field(default=None, description='报工数量')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    unqualified_quantity: float | None = Field(default=None, description='不合格数量')
    work_hours: float | None = Field(default=None, description='工时')
    start_time: datetime | None = Field(default=None, description='开始时间')
    end_time: datetime | None = Field(default=None, description='结束时间')
    equipment_id: int | None = Field(default=None, description='使用设备ID')
    equipment_name: str | None = Field(default=None, description='使用设备名称')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')


class WorkReportQueryModel(WorkReportModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class WorkReportPageQueryModel(WorkReportQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteWorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')


class MobileWorkReportListQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    limit: int = Field(default=50, description='返回记录条数')


class MobileWorkReportOrderQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='工单搜索关键字')
    limit: int = Field(default=12, description='返回工单条数')


class MobileWorkReportSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    report_type: str = Field(default='complete', description='报工类型：start/progress/complete')
    order_ref: str = Field(description='工单引用号')
    resource: str | None = Field(default=None, description='设备/资源')
    operator: str | None = Field(default=None, description='操作人员')
    actual_hours: float | None = Field(default=None, description='实际工时')
    setup_hours: float | None = Field(default=None, description='准备工时')
    progress: int | None = Field(default=100, description='完成进度')
    quality_result: str | None = Field(default=None, description='质量结果')
    part_margin_actual: float | None = Field(default=None, description='实际余量')
    material_hardness_actual: float | None = Field(default=None, description='实际硬度')
    estimated_completion: str | None = Field(default=None, description='预计完成时间')
    remark: str | None = Field(default=None, description='备注')
