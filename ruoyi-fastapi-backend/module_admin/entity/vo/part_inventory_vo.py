from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    inventory_no: str | None = Field(default=None, description='库存编号')
    inventory_type: str | None = Field(default=None, description='库存类别')
    inventory_type_label: str | None = Field(default=None, description='库存类别标签')
    warehouse_id: int | None = Field(default=None, description='仓库ID')
    warehouse_no: str | None = Field(default=None, description='仓库编号')
    warehouse_name: str | None = Field(default=None, description='仓库名称')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    quantity: float | None = Field(default=None, description='库存数量')
    unit: str | None = Field(default=None, description='单位')
    completed_operation_text: str | None = Field(default=None, description='已完成工序')
    completed_operation_json: list[dict[str, Any]] | dict[str, Any] | None = Field(
        default=None, description='已完成工序结构化快照'
    )
    stage_remark: str | None = Field(default=None, description='阶段说明')
    delivery_no: str | None = Field(default=None, description='发货单号')
    source_type: str | None = Field(default=None, description='库存来源')
    source_type_label: str | None = Field(default=None, description='库存来源标签')
    source_no: str | None = Field(default=None, description='来源单号')
    status: str | None = Field(default=None, description='质检状态')
    status_label: str | None = Field(default=None, description='质检状态标签')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class PartInventoryQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inventory_no: str | None = Field(default=None, description='库存编号')
    inventory_type: str | None = Field(default=None, description='库存类别')
    warehouse_id: int | None = Field(default=None, description='仓库ID')
    warehouse_no: str | None = Field(default=None, description='仓库编号')
    warehouse_name: str | None = Field(default=None, description='仓库名称')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    completed_operation_text: str | None = Field(default=None, description='已完成工序')
    delivery_no: str | None = Field(default=None, description='发货单号')
    source_type: str | None = Field(default=None, description='库存来源')
    source_no: str | None = Field(default=None, description='来源单号')
    status: str | None = Field(default=None, description='质检状态')
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PartInventoryPageQueryModel(PartInventoryQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeletePartInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
