from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ContractModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    contract_type: int | None = Field(default=None, description='合同类型')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    contract_name: str | None = Field(default=None, description='合同名称')
    contract_amount: Decimal | None = Field(default=None, description='合同金额')
    sign_date: datetime | None = Field(default=None, description='签约日期')
    priority: int | None = Field(default=None, description='优先级')
    delivery_method: int | None = Field(default=None, description='交付方式')
    effective_date: datetime | None = Field(default=None, description='生效日期')
    earliest_delivery_date: datetime | None = Field(default=None, description='最早交付日期')
    latest_delivery_date: datetime | None = Field(default=None, description='最晚交付日期')
    status: int | None = Field(default=None, description='状态')
    file_url: str | None = Field(default=None, description='附件地址')
    created_by: int | None = Field(default=None, description='创建人ID')
    created_by_name: str | None = Field(default=None, description='创建人名称')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    remark: str | None = Field(default=None, description='备注')


class ContractQueryModel(ContractModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ContractPageQueryModel(ContractQueryModel):
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页条数')


class ContractExportModel(ContractPageQueryModel):
    export_scope: str = Field(default='all', description='导出范围')
    ids: str | None = Field(default=None, description='导出ID列表')


class DeleteContractModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='删除ID集合')


class ContractChangeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    contract_id: int | None = Field(default=None, description='合同ID')
    change_type: int | None = Field(default=None, description='变更类型')
    change_reason: str | None = Field(default=None, description='变更原因')
    change_amount: Decimal | None = Field(default=None, description='变更金额')
    change_date: datetime | None = Field(default=None, description='变更日期')
    project_no: str | None = Field(default=None, description='项目编号')
    file_url: str | None = Field(default=None, description='附件地址')
    created_by: int | None = Field(default=None, description='创建人ID')
    created_by_name: str | None = Field(default=None, description='创建人名称')
    created_at: datetime | None = Field(default=None, description='创建时间')


class ContractPaymentPlanModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    contract_id: int | None = Field(default=None, description='合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    payment_stage: str | None = Field(default=None, description='付款阶段')
    stage_order: int | None = Field(default=None, description='阶段顺序')
    payment_ratio: Decimal | None = Field(default=None, description='付款比例')
    payment_amount: Decimal | None = Field(default=None, description='付款金额')
    payment_condition: str | None = Field(default=None, description='付款条件')
    payment_trigger: str | None = Field(default=None, description='触发节点')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人ID')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人ID')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class PaymentRecordModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    payment_no: str | None = Field(default=None, description='付款单号')
    contract_id: int | None = Field(default=None, description='合同ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    payment_plan_id: int | None = Field(default=None, description='付款计划ID')
    payment_amount: Decimal | None = Field(default=None, description='付款金额')
    payment_date: date | None = Field(default=None, description='付款日期')
    payment_method: str | None = Field(default=None, description='付款方式')
    payment_term: int | None = Field(default=None, description='付款期限(月)')
    invoice_status: int | None = Field(default=None, description='发票状态')
    invoice_no: str | None = Field(default=None, description='发票号')
    status: str | None = Field(default=None, description='状态')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人ID')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人ID')
    updated_at: datetime | None = Field(default=None, description='更新时间')
