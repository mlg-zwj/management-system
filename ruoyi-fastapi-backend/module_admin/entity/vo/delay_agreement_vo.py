from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DelayAgreementModel(BaseModel):
    """
    延期协议模型。
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    agreement_no: str | None = Field(default=None, description='协议编号')
    package_id: int | None = Field(default=None, description='承接记录ID')
    package_no: str | None = Field(default=None, description='承接单号')
    project_id: int | None = Field(default=None, description='项目ID')
    project_name: str | None = Field(default=None, description='项目名称')
    contract_id: int | None = Field(default=None, description='合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    delivery_change_id: int | None = Field(default=None, description='交期变更ID')
    original_date: date | None = Field(default=None, description='原交期')
    new_date: date | None = Field(default=None, description='新交期')
    delay_days: int | None = Field(default=None, description='延期天数')
    delay_reason: str | None = Field(default=None, description='延期原因')
    responsibility_type: str | None = Field(default=None, description='责任归属')
    deduction_amount: Decimal | None = Field(default=None, description='扣款金额')
    status: int | None = Field(default=1, description='状态')
    sign_status: int | None = Field(default=1, description='签署状态')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class DelayAgreementQueryModel(DelayAgreementModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')
