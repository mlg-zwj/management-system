from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OutsourceOrderModel(BaseModel):
    """
    委外采购/委外工单表对应 pydantic 模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_no: str | None = Field(default=None, description='委外单号')
    source_no: str | None = Field(default=None, description='源单')
    work_order_id: int | None = Field(default=None, description='关联工单ID')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具号')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    material: str | None = Field(default=None, description='材质')
    length: float | None = Field(default=None, description='长')
    width: float | None = Field(default=None, description='宽')
    height: float | None = Field(default=None, description='高')
    theoretical_weight: float | None = Field(default=None, description='理论重量（kg）')
    heat_treatment: str | None = Field(default=None, description='热处理')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_name: str | None = Field(default=None, description='工序名称')
    outsource_scope: str | None = Field(default=None, description='委外范围：part-零件委外 operation-工序委外')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    quantity: float | None = Field(default=None, description='数量')
    unit_price: float | None = Field(default=None, description='单价')
    accounting_unit_price: float | None = Field(default=None, description='核算单价')
    accounting_heat_treatment_fee: float | None = Field(default=None, description='核算热处理费')
    accounting_process: str | None = Field(default=None, description='核算加工工艺')
    accounting_processing_fee: float | None = Field(default=None, description='核算加工费')
    total_amount: float | None = Field(default=None, description='总计费用')
    currency: str | None = Field(default=None, description='币种')
    plan_delivery_date: datetime | None = Field(default=None, description='计划交付日期')
    actual_delivery_date: datetime | None = Field(default=None, description='实际交付日期')
    request_line_remark: str | None = Field(default=None, description='请购行备注')
    required_ship_date: date | None = Field(default=None, description='需求发货日期')
    required_receive_date: date | None = Field(default=None, description='需求收货日期')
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
    委外采购/委外工单不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class OutsourceOrderPageQueryModel(OutsourceOrderQueryModel):
    """
    委外采购/委外工单分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class OutsourceOrderExportModel(OutsourceOrderPageQueryModel):
    """
    委外采购单按模具导出查询模型
    """
    export_scope: str = Field(default='all', description='导出范围：page/selected/all')
    ids: str | None = Field(default=None, description='选中导出的委外工单ID列表')
    exact_mold_no: bool = Field(default=False, description='是否按模具号精确匹配')
    outsource_scope: str | None = Field(default=None, description='委外范围：part-零件委外 operation-工序委外')


class OutsourceOrderMoldModel(BaseModel):
    """
    委外管理中存在委外明细的模具
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='模具ID')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    mold_type: str | None = Field(default=None, description='模具类型')
    status: str | None = Field(default=None, description='模具状态')
    planned_end_time: datetime | None = Field(default=None, description='计划完成时间')
    order_count: int = Field(default=0, description='委外明细数量')
    part_count: int = Field(default=0, description='零件委外明细数量')
    operation_count: int = Field(default=0, description='工序委外明细数量')


class OutsourceOrderMoldPageQueryModel(BaseModel):
    """
    委外管理中模具分页查询模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')


class DeleteOutsourceOrderModel(BaseModel):
    """
    删除委外采购/委外工单模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的委外采购/委外工单ID列表')


class OutsourceTrackingModel(BaseModel):
    """
    委外跟踪记录表对应 pydantic 模型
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
