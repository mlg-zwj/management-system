from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    request_no: str | None = Field(default=None, description='申请单号')
    request_type: int | None = Field(default=None, description='申请类型：1-BOM驱动，2-手动申请')
    mold_no: str | None = Field(default=None, description='来源模具编号')
    material_no: str | None = Field(default=None, description='来源物料编号')
    title: str | None = Field(default=None, description='申请标题')
    total_amount: float | None = Field(default=None, description='预估总金额')
    status: int | None = Field(default=None, description='状态：0-待审批，1-已审批，2-已下单，3-已完成，4-已取消')
    applicant_id: int | None = Field(default=None, description='申请人ID')
    applicant_name: str | None = Field(default=None, description='申请人姓名')
    department: str | None = Field(default=None, description='申请部门')
    expected_date: datetime | None = Field(default=None, description='期望到货日期')
    approval_id: int | None = Field(default=None, description='审批人ID')
    approval_name: str | None = Field(default=None, description='审批人姓名')
    approval_time: datetime | None = Field(default=None, description='审批时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class PurchaseRequestQueryModel(PurchaseRequestModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PurchaseRequestPageQueryModel(PurchaseRequestQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeletePurchaseRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
