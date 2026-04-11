from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel


class PurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_no: str | None = Field(default=None, description='订单号')
    request_id: int | None = Field(default=None, description='采购申请单ID')
    request_no: str | None = Field(default=None, description='申请单号')
    contract_id: int | None = Field(default=None, description='合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    partner_id: int | None = Field(default=None, description='供应商ID')
    partner_name: str | None = Field(default=None, description='供应商名称')
    contact_person: str | None = Field(default=None, description='联系人')
    contact_phone: str | None = Field(default=None, description='联系电话')
    total_amount: float | None = Field(default=None, description='订单总金额')
    status: int | None = Field(default=None, description='状态：0-待确认，1-已确认，2-部分入库，3-已完成，4-已取消')
    order_date: datetime | None = Field(default=None, description='下单日期')
    expected_date: datetime | None = Field(default=None, description='预计到货日期')
    payment_status: int | None = Field(default=None, description='付款状态')
    payment_amount: float | None = Field(default=None, description='已付款金额')
    buyer_id: int | None = Field(default=None, description='采购员ID')
    buyer_name: str | None = Field(default=None, description='采购员姓名')
    buyer_phone: str | None = Field(default=None, description='采购员联系方式')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')
    detail_list: list[PurchaseOrderDetailModel] | None = Field(default=None, description='采购订单明细列表')


class PurchaseOrderQueryModel(PurchaseOrderModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PurchaseOrderPageQueryModel(PurchaseOrderQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeletePurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
