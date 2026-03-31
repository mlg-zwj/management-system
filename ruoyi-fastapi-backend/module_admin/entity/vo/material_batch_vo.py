from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialBatchModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    batch_no: str | None = Field(default=None, description='批次号')
    material_id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    quantity: float | None = Field(default=None, description='批次数量')
    remaining_quantity: float | None = Field(default=None, description='剩余数量')
    unit_price: float | None = Field(default=None, description='单价')
    partner_id: int | None = Field(default=None, description='供应商ID')
    partner_name: str | None = Field(default=None, description='供应商名称')
    supplier_batch_no: str | None = Field(default=None, description='供应商批次号')
    inbound_id: int | None = Field(default=None, description='入库单ID')
    inbound_no: str | None = Field(default=None, description='入库单号')
    production_date: datetime | None = Field(default=None, description='生产日期')
    expiry_date: datetime | None = Field(default=None, description='有效期')
    warehouse: str | None = Field(default=None, description='存放仓库')
    location: str | None = Field(default=None, description='存放位置')
    status: str | None = Field(default=None, description='状态')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class MaterialBatchQueryModel(MaterialBatchModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialBatchPageQueryModel(MaterialBatchQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteMaterialBatchModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
