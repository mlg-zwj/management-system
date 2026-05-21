from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OutsourceBatchModel(BaseModel):
    """
    委外批次模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    batch_no: str | None = Field(default=None, description='批次号')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具号')
    mold_name: str | None = Field(default=None, description='模具名称')
    outsource_scope: str | None = Field(default=None, description='委外范围：part-零件委外 operation-工序委外')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    status: int | None = Field(default=0, description='状态：0-草稿 1-已导出 2-已发外 3-已完成 4-已作废')
    item_count: int | None = Field(default=0, description='明细数量')
    total_quantity: float | None = Field(default=0, description='批次数量合计')
    total_amount: float | None = Field(default=0, description='批次金额合计')
    export_count: int | None = Field(default=0, description='导出次数')
    last_export_time: datetime | None = Field(default=None, description='最后导出时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class OutsourceBatchQueryModel(OutsourceBatchModel):
    """
    委外批次查询模型
    """
    status: int | None = Field(default=None, description='状态：0-草稿 1-已导出 2-已发外 3-已完成 4-已作废')
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class OutsourceBatchPageQueryModel(OutsourceBatchQueryModel):
    """
    委外批次分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class OutsourceBatchItemModel(BaseModel):
    """
    委外批次明细模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    batch_id: int | None = Field(default=None, description='批次ID')
    batch_no: str | None = Field(default=None, description='批次号快照')
    outsource_order_id: int | None = Field(default=None, description='委外工单ID')
    order_no: str | None = Field(default=None, description='委外单号快照')
    source_no: str | None = Field(default=None, description='源单快照')
    project_id: int | None = Field(default=None, description='项目ID快照')
    project_no: str | None = Field(default=None, description='项目编号快照')
    mold_id: int | None = Field(default=None, description='模具ID快照')
    mold_no: str | None = Field(default=None, description='模具号快照')
    part_id: int | None = Field(default=None, description='零件ID快照')
    part_no: str | None = Field(default=None, description='零件编号快照')
    part_name: str | None = Field(default=None, description='零件名称快照')
    material: str | None = Field(default=None, description='材质快照')
    length: float | None = Field(default=None, description='长快照')
    width: float | None = Field(default=None, description='宽快照')
    height: float | None = Field(default=None, description='高快照')
    theoretical_weight: float | None = Field(default=None, description='理论重量快照')
    heat_treatment: str | None = Field(default=None, description='热处理快照')
    process_id: int | None = Field(default=None, description='工艺ID快照')
    process_name: str | None = Field(default=None, description='工艺名称快照')
    operation_id: int | None = Field(default=None, description='工序ID快照')
    operation_name: str | None = Field(default=None, description='工序名称快照')
    outsource_scope: str | None = Field(default=None, description='委外范围快照')
    supplier_id: int | None = Field(default=None, description='供应商ID快照')
    supplier_name: str | None = Field(default=None, description='供应商名称快照')
    quantity: float | None = Field(default=None, description='数量快照')
    unit_price: float | None = Field(default=None, description='单价快照')
    accounting_unit_price: float | None = Field(default=None, description='核算单价快照')
    accounting_heat_treatment_fee: float | None = Field(default=None, description='核算热处理费快照')
    accounting_process: str | None = Field(default=None, description='核算加工工艺快照')
    accounting_processing_fee: float | None = Field(default=None, description='核算加工费快照')
    total_amount: float | None = Field(default=None, description='金额快照')
    request_line_remark: str | None = Field(default=None, description='请购行备注快照')
    required_ship_date: date | None = Field(default=None, description='需求发货日期快照')
    required_receive_date: date | None = Field(default=None, description='需求收货日期快照')
    sort_no: int | None = Field(default=0, description='排序号')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class OutsourceBatchItemPageQueryModel(OutsourceBatchItemModel):
    """
    委外批次明细分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class OutsourceBatchAddItemsModel(BaseModel):
    """
    批量加入委外批次明细模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    outsource_order_ids: list[int] = Field(description='需要加入批次的委外工单ID')


class DeleteOutsourceBatchModel(BaseModel):
    """
    删除委外批次模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的委外批次ID列表')


class DeleteOutsourceBatchItemModel(BaseModel):
    """
    删除委外批次明细模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的委外批次明细ID列表')
