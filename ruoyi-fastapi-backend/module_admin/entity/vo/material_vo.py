from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    category: str | None = Field(default=None, description='物料分类名称')
    material_type: str | None = Field(default=None, description='物料类型')
    material_category: str | None = Field(default=None, description='物料分类编码')
    inventory_mode: str | None = Field(default=None, description='库存模式')
    ownership_mode: str | None = Field(default=None, description='归属方式')
    is_standard: int | None = Field(default=1, description='是否标准物料')
    mold_id: int | None = Field(default=None, description='绑定模具ID')
    mold_no: str | None = Field(default=None, description='绑定模具编号')
    mold_name: str | None = Field(default=None, description='绑定模具名称')
    part_id: int | None = Field(default=None, description='绑定零件ID')
    board_part_code: str | None = Field(default=None, description='绑定零件编号')
    board_part_name: str | None = Field(default=None, description='绑定零件名称')
    inventory_identity_key: str | None = Field(default=None, description='库存识别键')
    dimension_control_mode: str | None = Field(default=None, description='尺寸管控模式')
    density: Decimal | None = Field(default=None, description='密度')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    unit_price: Decimal | None = Field(default=None, description='单价')
    stock_quantity: Decimal | None = Field(default=0, description='库存数量')
    safety_stock: Decimal | None = Field(default=0, description='安全库存')
    supplier_id: int | None = Field(default=None, description='默认供应商ID')
    supplier_name: str | None = Field(default=None, description='默认供应商名称')
    status: str | None = Field(default=None, description='状态')
    disabled_reason: str | None = Field(default=None, description='停用原因')
    disabled_at: datetime | None = Field(default=None, description='停用时间')
    disabled_by: int | None = Field(default=None, description='停用人')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='删除标记')


class MaterialQueryModel(MaterialModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialPageQueryModel(MaterialQueryModel):
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页条数')


class DeleteMaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='待删除的物料ID列表')


class MaterialStatusActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reason: str | None = Field(default=None, description='停用原因')
