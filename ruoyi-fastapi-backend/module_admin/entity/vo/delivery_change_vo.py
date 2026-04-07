from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DeliveryChangeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='主键')
    change_no: str | None = Field(default=None, description='变更单号')
    contract_id: int | None = Field(default=None, description='合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    project_name: str | None = Field(default=None, description='项目名称')
    package_id: int | None = Field(default=None, description='承接记录ID')
    package_no: str | None = Field(default=None, description='承接单号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    change_category: str | None = Field(default=None, description='变更归属')
    change_type: str | None = Field(default=None, description='变更类型')
    target_type: str | None = Field(default=None, description='对象类型')
    target_id: int | None = Field(default=None, description='对象ID')
    target_no: str | None = Field(default=None, description='对象编号')
    target_name: str | None = Field(default=None, description='对象名称')
    source_type: str | None = Field(default=None, description='来源类型')
    source_id: int | None = Field(default=None, description='来源单据ID')
    source_no: str | None = Field(default=None, description='来源单据号')
    impact_scope: str | None = Field(default=None, description='影响环节')
    impact_level: str | None = Field(default=None, description='影响等级')
    impact_desc: str | None = Field(default=None, description='影响说明')
    evaluation_status: str | None = Field(default='pending', description='评估状态')
    before_content: str | None = Field(default=None, description='变更前内容')
    after_content: str | None = Field(default=None, description='变更后内容')
    change_reason: str | None = Field(default=None, description='变更原因')
    change_amount: Decimal | None = Field(default=None, description='变更金额')
    change_date: date | None = Field(default=None, description='变更日期')
    responsible_dept_id: int | None = Field(default=None, description='责任部门ID')
    responsible_dept_name: str | None = Field(default=None, description='责任部门名称')
    responsible_user_id: int | None = Field(default=None, description='责任人ID')
    responsible_user_name: str | None = Field(default=None, description='责任人名称')
    sync_status: str | None = Field(default='pending', description='同步状态')
    remark: str | None = Field(default=None, description='备注')
    original_date: date | None = Field(default=None, description='原交期')
    new_date: date | None = Field(default=None, description='新交期')
    change_days: int | None = Field(default=None, description='变更天数')
    reason: str | None = Field(default=None, description='变更原因')
    impact_assessment: str | None = Field(default=None, description='影响评估')
    status: str | None = Field(default='pending', description='状态')
    approved_by: int | None = Field(default=None, description='审批人')
    approved_at: datetime | None = Field(default=None, description='审批时间')
    approval_remark: str | None = Field(default=None, description='审批备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class DeliveryChangeQueryModel(DeliveryChangeModel):
    status: str | None = Field(default=None, description='状态')
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class DeliveryChangePageQueryModel(DeliveryChangeQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteDeliveryChangeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)
    ids: str = Field(description='需要删除的交期变更ID列表')


class ApproveDeliveryChangeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)
    id: int = Field(description='交期变更ID')
    status: str = Field(description='审批状态：approved/rejected')
    approval_remark: str | None = Field(default=None, description='审批备注')
