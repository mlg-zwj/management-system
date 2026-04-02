from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AssemblyModel(BaseModel):
    """
    组装管理表对应pydantic模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    assembly_no: str | None = Field(default=None, description='组装单号')
    assembly_name: str | None = Field(default=None, description='组装名称')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    mold_name: str | None = Field(default=None, description='模具名称')
    status: int | None = Field(default=None, description='状态：0-待组装，1-组装中，2-已完成，3-已取消')
    priority: int | None = Field(default=None, description='优先级')
    planned_start_time: datetime | None = Field(default=None, description='计划开始时间')
    planned_end_time: datetime | None = Field(default=None, description='计划完成时间')
    actual_start_time: datetime | None = Field(default=None, description='实际开始时间')
    actual_end_time: datetime | None = Field(default=None, description='实际完成时间')
    progress: int | None = Field(default=None, description='进度百分比')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class AssemblyQueryModel(AssemblyModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class AssemblyPageQueryModel(AssemblyQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteAssemblyModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的组装ID列表')


class AssemblyActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: str | None = Field(default=None, description='备注/原因')
