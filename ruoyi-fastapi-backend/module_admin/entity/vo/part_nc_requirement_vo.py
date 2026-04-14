from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartNcRequirementModel(BaseModel):
    """
    零件程序单需求模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    part_id: int | None = Field(default=None, description='零件ID')
    process_id: int | None = Field(default=None, description='工艺ID')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='所属工序')
    requirement_type: str | None = Field(default='nc_program', description='需求类型')
    requirement_code: str | None = Field(default=None, description='需求编码')
    required_flag: int | None = Field(default=1, description='是否必须（0否1是）')
    source_type: str | None = Field(default='manual', description='来源类型')
    source_code: str | None = Field(default=None, description='来源字段编码')
    source_value: str | None = Field(default=None, description='来源原始值')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class DeletePartNcRequirementModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的需求ID列表')
