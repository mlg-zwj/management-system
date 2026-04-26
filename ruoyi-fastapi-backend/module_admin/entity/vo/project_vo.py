from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProjectModel(BaseModel):
    """
    项目表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    project_no: str | None = Field(default=None, description='项目编号')
    project_name: str | None = Field(default=None, description='项目名称')
    project_type: int | None = Field(default=None, description='项目类型：1-新模开发，2-备模制作，3-模具改模，4-其他')
    contract_no: str | None = Field(default=None, description='合同编号')
    is_outsourcing: int | None = Field(default=None, description='是否委外：0-否，1-是')
    outsource_type: Literal['normal', 'package'] | None = Field(
        default=None, description='委外类型：normal-普通委外，package-外部整套承接'
    )
    status: int | None = Field(default=None, description='项目状态')
    start_date: datetime | None = Field(default=None, description='启动日期')
    end_date: datetime | None = Field(default=None, description='预计完成日期')
    actual_start_date: datetime | None = Field(default=None, description='实际开始日期')
    production_end_date: datetime | None = Field(default=None, description='排产预计完成日期')
    actual_end_date: datetime | None = Field(default=None, description='实际完成日期')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    remark: str | None = Field(default=None, description='备注')


class ProjectQueryModel(ProjectModel):
    """
    项目管理不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ProjectPageQueryModel(ProjectQueryModel):
    """
    项目管理分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class ProjectExportModel(ProjectPageQueryModel):
    """
    项目导出查询模型
    """

    export_scope: str = Field(default='all', description='导出范围：page/selected/all')
    ids: str | None = Field(default=None, description='选中导出的项目ID列表')


class DeleteProjectModel(BaseModel):
    """
    删除项目模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的项目ID列表')
