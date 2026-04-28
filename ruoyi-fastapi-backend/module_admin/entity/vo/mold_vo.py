from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MoldModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    project_name: str | None = Field(default=None, description='项目名称')
    mold_type: str | None = Field(default=None, description='模具类型')
    cavity_num: int | None = Field(default=None, description='型腔数')
    material: str | None = Field(default=None, description='模具材料')
    weight: Decimal | None = Field(default=None, description='重量')
    dimension: str | None = Field(default=None, description='尺寸')
    drawing_no: str | None = Field(default=None, description='图号')
    drawing_version: str | None = Field(default=None, description='图纸版本')
    quantity: int | None = Field(default=None, description='模具数量')
    completed_quantity: int | None = Field(default=None, description='完成数量')
    material_complete: int | None = Field(default=None, description='材料齐套')
    part_complete: int | None = Field(default=None, description='零件齐套')
    material_complete_date: datetime | None = Field(default=None, description='材料齐套日期')
    part_complete_date: datetime | None = Field(default=None, description='零件齐套日期')
    status: str | None = Field(default=None, description='状态')
    planned_start_time: datetime | None = Field(default=None, description='计划开始时间')
    planned_end_time: datetime | None = Field(default=None, description='计划结束时间')
    delivery_date: datetime | None = Field(default=None, description='交期')
    actual_start_time: datetime | None = Field(default=None, description='实际开始时间')
    actual_end_time: datetime | None = Field(default=None, description='实际完成时间')
    priority: int | None = Field(default=None, description='优先级')
    assembly_status: int | None = Field(default=None, description='装配状态')
    trial_status: int | None = Field(default=None, description='试模状态')
    trial_count: int | None = Field(default=None, description='试模次数')
    trial_date: datetime | None = Field(default=None, description='最近试模日期')
    trial_result: str | None = Field(default=None, description='试模结果')
    is_complete: int | None = Field(default=None, description='是否完成')
    is_outsourced: int | None = Field(default=None, description='是否委外')
    outsource_status: str | None = Field(default=None, description='委外状态')
    outsource_supplier_id: int | None = Field(default=None, description='委外供应商ID')
    outsource_supplier_name: str | None = Field(default=None, description='委外供应商名称')
    outsource_id: str | None = Field(default=None, description='委外单ID')
    import_status: str | None = Field(default=None, description='导入状态')
    last_import_task_id: str | None = Field(default=None, description='最近导入任务ID')
    last_import_at: datetime | None = Field(default=None, description='最近导入时间')
    description: str | None = Field(default=None, description='描述')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='删除标记')
    created_by: int | None = Field(default=None, description='创建人ID')
    updated_by: int | None = Field(default=None, description='更新人ID')


class MoldQueryModel(MoldModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class MoldPageQueryModel(MoldQueryModel):
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页条数')


class DeleteMoldModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='删除ID集合')


class MoldAmountModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    project_id: int | None = Field(default=None, description='项目ID')
    contract_id: int | None = Field(default=None, description='合同ID')
    unit_price: Decimal | None = Field(default=None, description='单价')
    quantity: int | None = Field(default=None, description='数量')
    total_amount: Decimal | None = Field(default=None, description='总金额')
    tax_rate: Decimal | None = Field(default=None, description='税率')
    tax_amount: Decimal | None = Field(default=None, description='税额')
    pretax_amount: Decimal | None = Field(default=None, description='未税金额')
    amount_type: str | None = Field(default=None, description='金额类型')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人ID')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人ID')
    updated_at: datetime | None = Field(default=None, description='更新时间')
