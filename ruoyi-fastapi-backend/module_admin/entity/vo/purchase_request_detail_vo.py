from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    request_id: int | None = Field(default=None, description='采购申请单ID')
    request_no: str | None = Field(default=None, description='采购申请单号')
    material_requirement_id: int | None = Field(default=None, description='板料需求ID')
    scope_type: str | None = Field(default=None, description='需求范围：part/shared_group/mold_common')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    board_part_code: str | None = Field(default=None, description='拼料板零件编号')
    board_part_name: str | None = Field(default=None, description='拼料板零件名称')
    length: float | None = Field(default=None, description='长度(mm)')
    width: float | None = Field(default=None, description='宽度(mm)')
    height: float | None = Field(default=None, description='高度(mm)')
    weight: float | None = Field(default=None, description='重量(KG)')
    bom_id: int | None = Field(default=None, description='BOM ID')
    material_id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    quantity: float | None = Field(default=None, description='申请数量')
    unit_price: float | None = Field(default=None, description='单价')
    total_price: float | None = Field(default=None, description='总价')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    part_id: int | None = Field(default=None, description='零件ID')
    part_name: str | None = Field(default=None, description='零件名称')
    ordered_quantity: float | None = Field(default=None, description='已下单数量')
    inbound_quantity: float | None = Field(default=None, description='已到货数量')
    status: int | None = Field(default=None, description='状态')
    design_change_impact_flag: int | None = Field(default=None, description='设计变更影响标记')
    design_change_impact_note: str | None = Field(default=None, description='设计变更影响说明')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class PurchaseRequestDetailQueryModel(PurchaseRequestDetailModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PurchaseRequestDetailPageQueryModel(PurchaseRequestDetailQueryModel):
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页条数')


class DeletePurchaseRequestDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的ID集合')
