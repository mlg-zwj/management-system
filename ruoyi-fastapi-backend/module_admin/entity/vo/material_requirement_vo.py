from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialRequirementPartLinkModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    requirement_id: int | None = Field(default=None, description='物料需求ID')
    part_id: int | None = Field(default=None, description='零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    source_part_code: str | None = Field(default=None, description='来源零件编号')
    source_part_name: str | None = Field(default=None, description='来源零件名称')
    share_ratio: Decimal | None = Field(default=None, description='分摊比例')
    required_quantity: Decimal | None = Field(default=None, description='该零件占用需求数量')


class MaterialRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    part_id: int | None = Field(default=None, description='零件ID')
    scope_type: str | None = Field(default=None, description='需求范围')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    source_type: str | None = Field(default=None, description='来源类型')
    source_job_id: str | None = Field(default=None, description='远端job_id')
    source_subgraph_id: str | None = Field(default=None, description='远端subgraph_id')
    board_part_code: str | None = Field(default=None, description='拼料板零件编号')
    board_part_name: str | None = Field(default=None, description='拼料板零件名称')
    material_id: int | None = Field(default=None, description='本地物料ID')
    material_name: str | None = Field(default=None, description='物料名称')
    material_specification: str | None = Field(default=None, description='物料规格')
    length: Decimal | None = Field(default=None, description='长度(mm)')
    width: Decimal | None = Field(default=None, description='宽度(mm)')
    height: Decimal | None = Field(default=None, description='高度(mm)')
    weight: Decimal | None = Field(default=None, description='重量(KG)')
    quantity: Decimal | None = Field(default=None, description='数量')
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
    source_job_id: str | None = Field(default=None, description='远端job_id')
    total_group_count: int = Field(default=0, description='识别到的共料组数量')
    synced_requirement_count: int = Field(default=0, description='同步成功的需求数量')
    linked_part_count: int = Field(default=0, description='关联零件数量')
    message: str | None = Field(default=None, description='提示信息')


class MaterialRequirementQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = Field(default=None, description='模具ID')
    material_name: str | None = Field(default=None, description='材质/物料名称')
    shared_group_code: str | None = Field(default=None, description='共料组编码')
    scope_type: str | None = Field(default=None, description='需求类型')
