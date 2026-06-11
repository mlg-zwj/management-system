from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialInboundDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    inbound_id: int | None = Field(default=None, description='入库单ID')
    inbound_no: str | None = Field(default=None, description='入库单号')
    processor_inbound_target: str | None = Field(default=None, description='加工商入库目标')
    order_id: int | None = Field(default=None, description='采购订单ID')
    order_no: str | None = Field(default=None, description='采购订单号')
    order_detail_id: int | None = Field(default=None, description='采购订单明细ID')
    supplier_delivery_id: int | None = Field(default=None, description='供应商发货单ID')
    supplier_delivery_detail_id: int | None = Field(default=None, description='供应商发货明细ID')
    processor_delivery_id: int | None = Field(default=None, description='加工商发货单ID')
    processor_delivery_detail_id: int | None = Field(default=None, description='加工商发货明细ID')
    outsource_order_id: int | None = Field(default=None, description='委外工单ID')
    outsource_scope: str | None = Field(default=None, description='委外范围：part/operation')
    delivery_no: str | None = Field(default=None, description='Delivery no')
    is_last_operation: int | None = Field(default=None, description='Whether last operation: 0-no 1-yes')
    bom_id: int | None = Field(default=None, description='BOM ID')
    material_requirement_id: int | None = Field(default=None, description='钢料需求ID')
    material_id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    material_mark: str | None = Field(default=None, description='材质')
    material_category: str | None = Field(default=None, description='物料分类')
    ownership_mode_snapshot: str | None = Field(default=None, description='归属方式快照')
    ownership_mode_label: str | None = Field(default=None, description='归属方式标签')
    scope_type: str | None = Field(default=None, description='需求类型')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    board_part_code: str | None = Field(default=None, description='板件零件编号')
    board_part_name: str | None = Field(default=None, description='板件零件名称')
    inventory_identity_key: str | None = Field(default=None, description='库存识别键')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    length: float | None = Field(default=None, description='长度(mm)')
    width: float | None = Field(default=None, description='宽度(mm)')
    height: float | None = Field(default=None, description='高度(mm)')
    weight: float | None = Field(default=None, description='重量(KG)')
    order_quantity: float | None = Field(default=None, description='订单数量')
    inbound_quantity: float | None = Field(default=None, description='入库数量')
    qualified_quantity: float | None = Field(default=None, description='合格数量')
    unqualified_quantity: float | None = Field(default=None, description='不合格数量')
    assigned_quantity: float | None = Field(default=None, description='已归属/已分配数量')
    unassigned_quantity: float | None = Field(default=None, description='未分配数量')
    assignment_status: str | None = Field(default=None, description='归属/分配状态')
    assignment_status_label: str | None = Field(default=None, description='归属/分配状态标签')
    unit_price: float | None = Field(default=None, description='单价')
    total_price: float | None = Field(default=None, description='总价')
    batch_no: str | None = Field(default=None, description='批次号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    part_id: int | None = Field(default=None, description='零件ID')
    part_name: str | None = Field(default=None, description='零件名称')
    process_id: int | None = Field(default=None, description='工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_name: str | None = Field(default=None, description='工序名称')
    production_date: datetime | None = Field(default=None, description='生产日期')
    expiry_date: datetime | None = Field(default=None, description='有效期')
    inspect_result: int | None = Field(default=None, description='检验结果')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')


class MaterialInboundDetailQueryModel(MaterialInboundDetailModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')
    exclude_processor_part_inventory: bool | None = Field(default=None, description='排除加工商成品/半成品入库明细')
    require_active_material: bool | None = Field(default=None, description='仅返回未删除物料主档的入库明细')


class MaterialInboundDetailPageQueryModel(MaterialInboundDetailQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteMaterialInboundDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')
