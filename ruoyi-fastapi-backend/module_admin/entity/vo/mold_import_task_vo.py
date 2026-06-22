from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MoldImportTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键ID')
    task_id: str | None = Field(default=None, description='任务ID')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    status: str | None = Field(default=None, description='任务状态')
    zip_file_name: str | None = Field(default=None, description='ZIP文件名')
    workspace_root: str | None = Field(default=None, description='工作区路径')
    total_json_files: int | None = Field(default=None, description='JSON总数')
    skeleton_created_count: int | None = Field(default=None, description='骨架已落库数量')
    processed_part_count: int | None = Field(default=None, description='已处理零件数量')
    success_part_count: int | None = Field(default=None, description='成功零件数量')
    failed_part_count: int | None = Field(default=None, description='失败零件数量')
    generated_work_order_count: int = Field(default=0, description='已生成工单数量')
    current_part_no: str | None = Field(default=None, description='当前处理零件编号')
    current_stage: str | None = Field(default=None, description='当前阶段')
    error_summary: str | None = Field(default=None, description='错误摘要')
    part_failures_json: str | None = Field(default=None, description='失败零件明细JSON')
    started_at: datetime | None = Field(default=None, description='开始时间')
    finished_at: datetime | None = Field(default=None, description='完成时间')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人ID')
    updated_by: int | None = Field(default=None, description='更新人ID')


class MoldImportTaskLaunchResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: str = Field(description='任务ID')
    mold_id: int = Field(description='模具ID')
    mold_no: str = Field(description='模具编号')
    status: str = Field(description='任务状态')
    total_json_files: int = Field(description='JSON总数')
    skeleton_created_count: int = Field(description='骨架已落库数量')


class MoldImportTaskProgressModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: str = Field(description='任务ID')
    mold_id: int = Field(description='模具ID')
    mold_no: str = Field(description='模具编号')
    status: str = Field(description='任务状态')
    current_stage: str | None = Field(default=None, description='当前阶段')
    current_part_no: str | None = Field(default=None, description='当前处理零件编号')
    total_json_files: int = Field(description='JSON总数')
    skeleton_created_count: int = Field(description='骨架已落库数量')
    processed_part_count: int = Field(description='已处理零件数量')
    success_part_count: int = Field(description='成功零件数量')
    failed_part_count: int = Field(description='失败零件数量')
    generated_work_order_count: int = Field(default=0, description='已生成工单数量')
    error_summary: str | None = Field(default=None, description='错误摘要')
    started_at: datetime | None = Field(default=None, description='开始时间')
    finished_at: datetime | None = Field(default=None, description='完成时间')
