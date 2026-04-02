from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignChangeModel(BaseModel):
    """
    设变申请单对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    change_no: str | None = Field(default=None, description='设变单号')
    change_name: str | None = Field(default=None, description='设变名称')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    package_id: int | None = Field(default=None, description='承接记录ID')
    package_no: str | None = Field(default=None, description='承接单号')
    contract_id: int | None = Field(default=None, description='关联合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    mold_id: int | None = Field(default=None, description='关联模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='关联零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    process_id: int | None = Field(default=None, description='关联工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    change_type: int | None = Field(default=None, description='设变类型')
    change_source: str | None = Field(default=None, description='设变来源')
    urgency: int | None = Field(default=None, description='紧急程度')
    reason: str | None = Field(default=None, description='设变原因')
    change_content: str | None = Field(default=None, description='设变内容描述')
    impact_analysis: str | None = Field(default=None, description='影响分析')
    estimated_cost: Decimal | None = Field(default=None, description='预估费用')
    estimated_days: int | None = Field(default=None, description='预估工期影响(天)')
    fee_type: int | None = Field(default=None, description='费用承担')
    status: int | None = Field(default=None, description='状态')
    applicant_id: int | None = Field(default=None, description='申请人ID')
    applicant_name: str | None = Field(default=None, description='申请人姓名')
    apply_date: date | None = Field(default=None, description='申请日期')
    reviewer_id: int | None = Field(default=None, description='评审人ID')
    review_date: date | None = Field(default=None, description='评审日期')
    review_comment: str | None = Field(default=None, description='评审意见')
    confirmer_id: int | None = Field(default=None, description='客户确认人ID')
    confirm_date: date | None = Field(default=None, description='确认日期')
    file_url: str | None = Field(default=None, description='设变文件地址')
    generated_contract_change_id: int | None = Field(default=None, description='生成的合同变更记录ID')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人ID')
    updated_by: int | None = Field(default=None, description='更新人ID')
    remark: str | None = Field(default=None, description='备注')


class DesignChangePageQueryModel(DesignChangeModel):
    """
    设变申请分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteDesignChangeModel(BaseModel):
    """
    删除设变申请模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的设变申请ID列表')


class DesignChangeReviewModel(BaseModel):
    """
    设变评审模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    
    id: int = Field(description='设变申请ID')
    review_result: int = Field(description='评审结果：1-通过 0-不通过')
    review_comment: str | None = Field(default=None, description='评审意见')


class DesignChangeConfirmModel(BaseModel):
    """
    设变确认模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    
    id: int = Field(description='设变申请ID')
    confirm_result: int = Field(description='确认结果：1-确认执行 0-拒绝执行')
    confirm_comment: str | None = Field(default=None, description='确认说明')
