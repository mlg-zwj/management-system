from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WorkReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_id: int | None = Field(default=None, description='工单ID')
    order_no: str | None = Field(default=None, description='工单号')
    mold_no: str | None = Field(default=None, description='模具号')
    part_no: str | None = Field(default=None, description='零件号')
    part_name: str | None = Field(default=None, description='零件名称')
    worker_id: int | None = Field(default=None, description='报工人ID')
    worker_name: str | None = Field(default=None, description='报工人姓名')
    report_type: int | None = Field(
        default=None, description='执行类型：1-开工，2-报工(历史保留)，3-完工，4-关闭，5-质检'
    )
    report_quantity: float | None = Field(default=None, description='本次数量（完工数量或质检数量）')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    unqualified_quantity: float | None = Field(default=None, description='不合格数量')
    work_hours: float | None = Field(default=None, description='工时')
    start_time: datetime | None = Field(default=None, description='开始时间')
    end_time: datetime | None = Field(default=None, description='结束时间')
    equipment_id: int | None = Field(default=None, description='使用设备ID')
    equipment_name: str | None = Field(default=None, description='使用设备名称')
    finished_inventory_warehouse_id: int | None = Field(default=None, description='成品入库仓库ID')
    finished_inventory_quantity: float | None = Field(default=None, description='成品入库数量')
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
