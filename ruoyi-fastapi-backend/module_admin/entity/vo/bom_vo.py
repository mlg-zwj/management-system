from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class BomModel(BaseModel):
    """
    物料清单表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    bom_no: str | None = Field(default=None, description='BOM编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件ID')
    part_name: str | None = Field(default=None, description='零件名称')
    material_id: int | None = Field(default=None, description='物料ID')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    quantity: Decimal | None = Field(default=None, description='需求数量')
    unit: str | None = Field(default=None, description='单位')
    stock_quantity: Decimal | None = Field(default=None, description='库存数量')
    shortage_quantity: Decimal | None = Field(default=None, description='缺料数量')
    is_purchased: int | None = Field(default=None, description='是否已采购')
    purchase_id: int | None = Field(default=None, description='采购单ID')
    expected_date: date | None = Field(default=None, description='预计到货日期')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')

class BomQueryModel(BomModel):
    """
    物料清单管理不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')

class BomPageQueryModel(BomQueryModel):
    """
    物料清单管理分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')

class DeleteBomModel(BaseModel):
    """
    删除物料清单模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的BOM ID列表')
