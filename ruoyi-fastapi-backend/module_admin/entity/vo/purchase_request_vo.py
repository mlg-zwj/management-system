from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    request_no: str | None = Field(default=None, description='采购申请单号')
    request_type: int | None = Field(default=None, description='申请类型：1-BOM驱动，2-手动申请，3-板料采购')
    title: str | None = Field(default=None, description='采购申请标题')
    total_amount: float | None = Field(default=None, description='总金额')
    status: int | None = Field(default=None, description='状态：0-待审批 1-已审批 2-采购中 3-已完成 4-已取消')
    applicant_id: int | None = Field(default=None, description='申请人ID')
    applicant_name: str | None = Field(default=None, description='申请人姓名')
    department: str | None = Field(default=None, description='申请部门')
    expected_date: datetime | None = Field(default=None, description='期望到货日期')
    approval_id: int | None = Field(default=None, description='审批人ID')
    approval_name: str | None = Field(default=None, description='审批人姓名')
    approval_time: datetime | None = Field(default=None, description='审批时间')
    remark: str | None = Field(default=None, description='备注')
    material_category_summary: str | None = Field(default=None, description='物料分类汇总')
    procurement_strategy_summary: str | None = Field(default=None, description='采购策略汇总')
    decision_status: str | None = Field(default=None, description='决策状态')
    decision_status_label: str | None = Field(default=None, description='决策状态标签')
    final_supplier_summary: str | None = Field(default=None, description='最终供应商汇总')
    detail_count: int | None = Field(default=None, description='明细数量')
    confirmed_detail_count: int | None = Field(default=None, description='已确认供应商明细数量')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class PurchaseRequestQueryModel(PurchaseRequestModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')
    request_type_list: str | None = Field(default=None, description='申请类型列表，逗号分隔')


class PurchaseRequestPageQueryModel(PurchaseRequestQueryModel):
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页条数')


class DeletePurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的ID集合')
