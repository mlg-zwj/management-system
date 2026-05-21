from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class BomModel(BaseModel):
    """
    物料清单表对应 pydantic 模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    bom_no: str | None = Field(default=None, description='BOM 编号')
    mold_id: int | None = Field(default=None, description='模具 ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件 ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    material_id: int | None = Field(default=None, description='物料 ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    length: Decimal | None = Field(default=None, description='长')
    width: Decimal | None = Field(default=None, description='宽')
    height: Decimal | None = Field(default=None, description='高')
    quantity: Decimal | None = Field(default=None, description='需求数量')
    unit: str | None = Field(default=None, description='单位')
    weight: Decimal | None = Field(default=None, description='重量')
    heat_treatment: str | None = Field(default=None, description='热处理')
    material_unit_price: Decimal | None = Field(default=None, description='材料单价')
    material_fee: Decimal | None = Field(default=None, description='材料费')
    heat_treatment_unit_price: Decimal | None = Field(default=None, description='热处理单价')
    heat_treatment_fee: Decimal | None = Field(default=None, description='热处理费')
    process_name: str | None = Field(default=None, description='工艺')
    processing_fee: Decimal | None = Field(default=None, description='加工费')
    total_amount: Decimal | None = Field(default=None, description='总计')
    stock_quantity: Decimal | None = Field(default=None, description='库存数量')
    total_stock_quantity: Decimal | None = Field(default=None, description='总库存数量')
    assigned_quantity: Decimal | None = Field(default=None, description='已归属/已分配数量')
    available_quantity: Decimal | None = Field(default=None, description='可用指定料数量')
    unassigned_quantity: Decimal | None = Field(default=None, description='未分配数量')
    reserved_quantity: Decimal | None = Field(default=None, description='已预占数量')
    issued_quantity: Decimal | None = Field(default=None, description='已领料数量')
    consumed_quantity: Decimal | None = Field(default=None, description='已消耗数量')
    shortage_quantity: Decimal | None = Field(default=None, description='缺料数量')
    allocated_quantity: Decimal | None = Field(default=None, description='已分配数量')
    purchase_status: str | None = Field(default=None, description='采购状态')
    is_purchased: int | None = Field(default=None, description='是否已采购')
    purchase_id: int | None = Field(default=None, description='采购单 ID')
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
    purchase_status: str | None = Field(default=None, description='采购状态')


class BomPageQueryModel(BomQueryModel):
    """
    物料清单管理分页查询模型
    """

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class BomReportQueryModel(BomQueryModel):
    """
    BOM 报表查询模型
    """


class DeleteBomModel(BaseModel):
    """
    删除物料清单模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的 BOM ID 列表')
