from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialRequirementPartLinkModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='??')
    requirement_id: int | None = Field(default=None, description='????ID')
    part_id: int | None = Field(default=None, description='??ID')
    part_no: str | None = Field(default=None, description='????')
    part_name: str | None = Field(default=None, description='????')
    source_part_code: str | None = Field(default=None, description='??????')
    source_part_name: str | None = Field(default=None, description='??????')
    share_ratio: Decimal | None = Field(default=None, description='????')
    required_quantity: Decimal | None = Field(default=None, description='????')


class MaterialRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='??')
    mold_id: int | None = Field(default=None, description='??ID')
    mold_no: str | None = Field(default=None, description='????')
    mold_name: str | None = Field(default=None, description='????')
    part_id: int | None = Field(default=None, description='??ID')
    scope_type: str | None = Field(default=None, description='????')
    shared_group_code: str | None = Field(default=None, description='?????')
    source_type: str | None = Field(default=None, description='????')
    source_job_id: str | None = Field(default=None, description='??job_id')
    source_subgraph_id: str | None = Field(default=None, description='??subgraph_id')
    board_part_code: str | None = Field(default=None, description='??????')
    board_part_name: str | None = Field(default=None, description='??????')
    material_id: int | None = Field(default=None, description='????ID')
    material_no: str | None = Field(default=None, description='??????')
    material_name: str | None = Field(default=None, description='????')
    material_category: str | None = Field(default=None, description='????')
    material_specification: str | None = Field(default=None, description='????')
    unit: str | None = Field(default=None, description='??')
    board_type_label: str | None = Field(default=None, description='?????')
    inventory_identity_key: str | None = Field(default=None, description='?????')
    length: Decimal | None = Field(default=None, description='??(mm)')
    width: Decimal | None = Field(default=None, description='??(mm)')
    height: Decimal | None = Field(default=None, description='??(mm)')
    weight: Decimal | None = Field(default=None, description='??(KG)')
    quantity: Decimal | None = Field(default=None, description='??')
    remark: str | None = Field(default=None, description='??')
    created_by: int | None = Field(default=None, description='???')
    created_at: datetime | None = Field(default=None, description='????')
    updated_by: int | None = Field(default=None, description='???')
    updated_at: datetime | None = Field(default=None, description='????')
    is_deleted: int | None = Field(default=None, description='????')
    linked_parts: list[MaterialRequirementPartLinkModel] = Field(default_factory=list, description='??????')


class MaterialRequirementSyncResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = Field(default=None, description='??ID')
    mold_no: str | None = Field(default=None, description='????')
    source_job_id: str | None = Field(default=None, description='??job_id')
    total_group_count: int = Field(default=0, description='?????')
    synced_requirement_count: int = Field(default=0, description='??????')
    linked_part_count: int = Field(default=0, description='??????')
    message: str | None = Field(default=None, description='????')


class MaterialRequirementQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = Field(default=None, description='??ID')
    material_name: str | None = Field(default=None, description='??/????')
    material_category: str | None = Field(default=None, description='????')
    shared_group_code: str | None = Field(default=None, description='?????')
    scope_type: str | None = Field(default=None, description='????')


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
