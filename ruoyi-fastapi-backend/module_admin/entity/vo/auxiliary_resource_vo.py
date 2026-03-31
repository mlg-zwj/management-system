from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AuxiliaryResourceModel(BaseModel):
    """
    辅资源表对应 pydantic 模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='主键')
    code: str | None = Field(default=None, description='编码')
    type: str | None = Field(default=None, description='类型')
    quantity: int | None = Field(default=None, description='数量')
    installation_duration: str | None = Field(default=None, description='安装时长')
    disassembly_duration: str | None = Field(default=None, description='拆卸时长')
    description: str | None = Field(default=None, description='描述')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    remark: str | None = Field(default=None, description='备注')
    is_deleted: int | None = Field(default=None, description='软删除标记')


class AuxiliaryResourceQueryModel(AuxiliaryResourceModel):
    """
    辅资源不分页查询模型
    """

    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class AuxiliaryResourcePageQueryModel(AuxiliaryResourceQueryModel):
    """
    辅资源分页查询模型
    """

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteAuxiliaryResourceModel(BaseModel):
    """
    删除辅资源模型
    """

    model_config = ConfigDict(alias_generator=to_camel)
    ids: str = Field(description='需要删除的辅资源ID列表')
