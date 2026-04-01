from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel


class MaterialInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    inbound_no: str | None = Field(default=None, description='入库单号')
    order_id: int | None = Field(default=None, description='采购订单ID')
    order_no: str | None = Field(default=None, description='采购订单号')
    partner_id: int | None = Field(default=None, description='供应商ID')
    partner_name: str | None = Field(default=None, description='供应商名称')
    inbound_type: int | None = Field(default=None, description='入库类型')
    total_quantity: float | None = Field(default=None, description='入库总数量')
    total_amount: float | None = Field(default=None, description='入库总金额')
    status: int | None = Field(default=None, description='状态')
    inbound_date: datetime | None = Field(default=None, description='入库日期')
    warehouse: str | None = Field(default=None, description='入库仓库')
    inspector_id: int | None = Field(default=None, description='检验人ID')
    inspector_name: str | None = Field(default=None, description='检验人姓名')
    inspect_time: datetime | None = Field(default=None, description='检验时间')
    inspect_result: int | None = Field(default=None, description='检验结果')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')
    detail_list: List[MaterialInboundDetailModel] | None = Field(default=None, description='入库明细列表')


class MaterialInboundQueryModel(MaterialInboundModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MaterialInboundPageQueryModel(MaterialInboundQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteMaterialInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
