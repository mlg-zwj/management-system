from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialRequirementPartLinkModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='关联ID')
    requirement_id: int | None = Field(default=None, description='需求ID')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    source_part_code: str | None = Field(default=None, description='来源零件编号')
    source_part_name: str | None = Field(default=None, description='来源零件名称')
    share_ratio: Decimal | None = Field(default=None, description='分摊比例')
    required_quantity: Decimal | None = Field(default=None, description='需求数量')


class MaterialRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='需求ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件ID')
    scope_type: str | None = Field(default=None, description='需求范围类型')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    source_type: str | None = Field(default=None, description='来源类型')
    source_job_id: str | None = Field(default=None, description='来源任务Job ID')
    source_subgraph_id: str | None = Field(default=None, description='来源子图ID')
    board_part_code: str | None = Field(default=None, description='零件编号')
    board_part_name: str | None = Field(default=None, description='零件名称')
    material_id: int | None = Field(default=None, description='标准物料ID')
    material_no: str | None = Field(default=None, description='标准物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    material_category: str | None = Field(default=None, description='物料分类')
    material_specification: str | None = Field(default=None, description='物料规格')
    unit: str | None = Field(default=None, description='单位')
    board_type_label: str | None = Field(default=None, description='板料类型标签')
    inventory_identity_key: str | None = Field(default=None, description='库存识别键')
    length: Decimal | None = Field(default=None, description='长度(mm)')
    width: Decimal | None = Field(default=None, description='宽度(mm)')
    height: Decimal | None = Field(default=None, description='高度(mm)')
    weight: Decimal | None = Field(default=None, description='重量(KG)')
    quantity: Decimal | None = Field(default=None, description='数量')
    assigned_quantity: Decimal | None = Field(default=None, description='已分配数量')
    allocated_quantity: Decimal | None = Field(default=None, description='已分配数量')
    available_quantity: Decimal | None = Field(default=None, description='可用数量')
    stock_quantity: Decimal | None = Field(default=None, description='库存数量')
    unassigned_quantity: Decimal | None = Field(default=None, description='未分配数量')
    reserved_quantity: Decimal | None = Field(default=None, description='已预占数量')
    shortage_quantity: Decimal | None = Field(default=None, description='缺口数量')
    requested_quantity: Decimal | None = Field(default=None, description='已请购数量')
    ordered_quantity: Decimal | None = Field(default=None, description='已下单数量')
    inbound_quantity: Decimal | None = Field(default=None, description='已入库数量')
    open_purchase_quantity: Decimal | None = Field(default=None, description='在途采购数量')
    pending_purchase_quantity: Decimal | None = Field(default=None, description='可补采数量')
    purchase_status: str | None = Field(default=None, description='采购状态')
    expected_date: datetime | None = Field(default=None, description='预计到货')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='删除标记')
    linked_parts: list[MaterialRequirementPartLinkModel] = Field(default_factory=list, description='关联零件列表')


class MaterialRequirementSyncResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    source_job_id: str | None = Field(default=None, description='来源任务Job ID')
    total_group_count: int = Field(default=0, description='总分组数')
    synced_requirement_count: int = Field(default=0, description='已同步需求数')
    linked_part_count: int = Field(default=0, description='已关联零件数')
    message: str | None = Field(default=None, description='结果说明')


class MaterialRequirementQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = Field(default=None, description='模具ID')
    material_name: str | None = Field(default=None, description='材质/物料名称')
    material_category: str | None = Field(default=None, description='物料分类')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    scope_type: str | None = Field(default=None, description='需求范围类型')


class MaterialRequirementEditModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int = Field(description='需求ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    part_id: int | None = Field(default=None, description='零件ID')
    scope_type: str | None = Field(default=None, description='需求类型')
    material_name: str | None = Field(default=None, description='材质')
    material_category: str | None = Field(default=None, description='物料种类')
    unit: str | None = Field(default=None, description='单位')
    length: Decimal | None = Field(default=None, description='长度(mm)')
    width: Decimal | None = Field(default=None, description='宽度(mm)')
    height: Decimal | None = Field(default=None, description='高度(mm)')
    weight: Decimal | None = Field(default=None, description='重量(KG)')
    quantity: Decimal | None = Field(default=None, description='数量')
    remark: str | None = Field(default=None, description='备注')
    updated_by: int | None = Field(default=None, description='更新人')


class MaterialRequirementCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int = Field(description='模具ID')
    part_id: int = Field(description='零件ID')
    scope_type: str = Field(description='需求类型')
    material_name: str | None = Field(default=None, description='材质')
    material_category: str | None = Field(default=None, description='物料种类')
    unit: str | None = Field(default=None, description='单位')
    quantity: Decimal | None = Field(default=None, description='数量')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')


class DeleteMaterialRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需求ID，多个以逗号分隔')
