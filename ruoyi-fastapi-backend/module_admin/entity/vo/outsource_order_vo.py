from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OutsourceOrderModel(BaseModel):
    """
    委外工单表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_no: str | None = Field(default=None, description='委外单号')
    work_order_id: int | None = Field(default=None, description='关联工单ID')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_name: str | None = Field(default=None, description='工序名称')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    quantity: float | None = Field(default=None, description='委外数量')
    unit_price: float | None = Field(default=None, description='单价')
    total_amount: float | None = Field(default=None, description='总金额')
    currency: str | None = Field(default=None, description='币种')
    plan_delivery_date: datetime | None = Field(default=None, description='计划交付日期')
    actual_delivery_date: datetime | None = Field(default=None, description='实际交付日期')
    outsource_start_time: datetime | None = Field(default=None, description='委外开始时间')
    outsource_end_time: datetime | None = Field(default=None, description='委外结束时间')
    status: int | None = Field(default=None, description='状态：0-待发单 1-已发单 2-生产中 3-已完成 4-已取消')
    priority: int | None = Field(default=None, description='优先级：0-普通 1-加急 2-特急')
    quality_status: int | None = Field(default=None, description='质检状态：0-待检 1-合格 2-不合格')
    contact_person: str | None = Field(default=None, description='联系人')
    contact_phone: str | None = Field(default=None, description='联系电话')
    delivery_address: str | None = Field(default=None, description='送货地址')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class OutsourceOrderQueryModel(OutsourceOrderModel):
    """
    委外工单不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class OutsourceOrderPageQueryModel(OutsourceOrderQueryModel):
    """
    委外工单分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteOutsourceOrderModel(BaseModel):
    """
    删除委外工单模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的委外工单ID列表')


class OutsourceTrackingModel(BaseModel):
    """
    委外跟踪记录表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    outsource_order_id: int | None = Field(default=None, description='委外工单ID')
    tracking_type: int | None = Field(default=None, description='跟踪类型：1-进度更新 2-质检记录 3-交付记录 4-其他')
    tracking_content: str | None = Field(default=None, description='跟踪内容')
    progress_percent: int | None = Field(default=None, description='进度百分比')
    quantity_completed: float | None = Field(default=None, description='已完成数量')
    quantity_qualified: float | None = Field(default=None, description='合格数量')
    tracking_time: datetime | None = Field(default=None, description='跟踪时间')
    tracker_id: int | None = Field(default=None, description='跟踪人ID')
    tracker_name: str | None = Field(default=None, description='跟踪人姓名')
    attachment_url: str | None = Field(default=None, description='附件地址')
    created_at: datetime | None = Field(default=None, description='创建时间')
    created_by: int | None = Field(default=None, description='创建人')


class OutsourceTrackingQueryModel(BaseModel):
    """
    委外跟踪记录查询模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    outsource_order_id: int | None = Field(default=None, description='委外工单ID')
    tracking_type: int | None = Field(default=None, description='跟踪类型')


class OutsourceOrderStatusModel(BaseModel):
    """
    更新委外工单状态模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: int = Field(description='委外工单ID')
    status: int | None = Field(default=None, description='状态')
    quality_status: int | None = Field(default=None, description='质检状态')
    actual_delivery_date: datetime | None = Field(default=None, description='实际交付日期')
    remark: str | None = Field(default=None, description='备注')
