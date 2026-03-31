from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProjectNodeModel(BaseModel):
    """
    项目流程节点表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    project_id: int | None = Field(default=None, description='项目ID')
    node_code: str | None = Field(default=None, description='节点编码')
    node_name: str | None = Field(default=None, description='节点名称')
    node_type: str | None = Field(default=None, description='节点类型：设计/采购/加工/组装/试模/整修/入库')
    department_id: int | None = Field(default=None, description='负责部门ID')
    assignee_id: int | None = Field(default=None, description='负责人ID')
    plan_start_date: datetime | None = Field(default=None, description='计划开始日期')
    plan_end_date: datetime | None = Field(default=None, description='计划完成日期')
    actual_start_date: datetime | None = Field(default=None, description='实际开始日期')
    actual_end_date: datetime | None = Field(default=None, description='实际完成日期')
    status: int | None = Field(default=None, description='节点状态：0-未开始 1-进行中 2-完成 3-暂停 4-取消')
    progress: int | None = Field(default=None, description='进度百分比(0-100)')
    sort_order: int | None = Field(default=None, description='排序')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class ProjectNodeQueryModel(ProjectNodeModel):
    """
    项目流程节点不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class ProjectNodePageQueryModel(ProjectNodeQueryModel):
    """
    项目流程节点分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteProjectNodeModel(BaseModel):
    """
    删除项目流程节点模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的项目流程节点ID列表')


class ProjectNodeProgressModel(BaseModel):
    """
    更新节点进度模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: int = Field(description='节点ID')
    status: int | None = Field(default=None, description='节点状态')
    progress: int | None = Field(default=None, description='进度百分比')
    actual_start_date: datetime | None = Field(default=None, description='实际开始日期')
    actual_end_date: datetime | None = Field(default=None, description='实际完成日期')
    remark: str | None = Field(default=None, description='备注')
