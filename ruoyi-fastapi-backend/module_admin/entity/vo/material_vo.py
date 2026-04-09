from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    category: str | None = Field(default=None, description='类别')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='基本单位')
    unit_price: Decimal | None = Field(default=None, description='单价')
    stock_quantity: Decimal | None = Field(default=0, description='库存数量')
    safety_stock: Decimal | None = Field(default=0, description='安全库存')
    supplier_id: int | None = Field(default=None, description='默认供应商ID')
    supplier_name: str | None = Field(default=None, description='默认供应商名称')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class MaterialQueryModel(MaterialModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialPageQueryModel(MaterialQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteMaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的物料ID列表')
