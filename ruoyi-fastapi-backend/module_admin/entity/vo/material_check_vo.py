from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialCheckRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    check_no: str | None = Field(default=None, description='检查单号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    project_name: str | None = Field(default=None, description='项目名称')
    total_items: int | None = Field(default=None, description='物料总项数')
    complete_items: int | None = Field(default=None, description='齐套项数')
    incomplete_items: int | None = Field(default=None, description='缺料项数')
    complete_rate: float | None = Field(default=None, description='齐套率')
    status: int | None = Field(default=None, description='状态')
    check_result: int | None = Field(default=None, description='检查结果')
    checker_id: int | None = Field(default=None, description='检查人ID')
    checker_name: str | None = Field(default=None, description='检查人姓名')
    check_time: datetime | None = Field(default=None, description='检查时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class MaterialCheckRecordQueryModel(MaterialCheckRecordModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialCheckRecordPageQueryModel(MaterialCheckRecordQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteMaterialCheckRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')


class MaterialCheckDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    record_id: int | None = Field(default=None, description='检查记录ID')
    check_no: str | None = Field(default=None, description='检查单号')
    bom_id: int | None = Field(default=None, description='BOM ID')
    material_id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    required_quantity: float | None = Field(default=None, description='需求数量')
    total_stock_quantity: float | None = Field(default=None, description='总库存数量')
    assigned_quantity: float | None = Field(default=None, description='已归属/已分配数量')
    available_quantity: float | None = Field(default=None, description='可用库存')
    unassigned_quantity: float | None = Field(default=None, description='未分配数量')
    reserved_quantity: float | None = Field(default=None, description='已预占数量')
    issued_quantity: float | None = Field(default=None, description='已领料数量')
    consumed_quantity: float | None = Field(default=None, description='已消耗数量')
    shortage_quantity: float | None = Field(default=None, description='缺料数量')
    is_complete: int | None = Field(default=None, description='是否齐套')
    part_id: int | None = Field(default=None, description='零件ID')
    part_name: str | None = Field(default=None, description='零件名称')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class MaterialCheckDetailQueryModel(MaterialCheckDetailModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialCheckDetailPageQueryModel(MaterialCheckDetailQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')
