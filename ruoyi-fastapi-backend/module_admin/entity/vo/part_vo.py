from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartModel(BaseModel):
    """
    零件表对应 Pydantic 模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    process_id: str | None = Field(default=None, description='工艺路线ID')
    process_name: str | None = Field(default=None, description='工艺路线名称')
    category: str | None = Field(default=None, description='零件类别')
    material: str | None = Field(default=None, description='材料')
    weight: Decimal | None = Field(default=None, description='重量(KG)')
    dimension: str | None = Field(default=None, description='尺寸规格')
    drawing_no: str | None = Field(default=None, description='图号')
    drawing_version: str | None = Field(default=None, description='图纸版本')
    hardness: str | None = Field(default=None, description='硬度要求')
    surface_treatment: str | None = Field(default=None, description='表面处理')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    length: Decimal | None = Field(default=None, description='长度(mm)')
    width: Decimal | None = Field(default=None, description='宽度(mm)')
    height: Decimal | None = Field(default=None, description='高度(mm)')
    quantity: int | None = Field(default=None, description='需求数量')
    completed_quantity: int | None = Field(default=None, description='已完成数量')
    status: str | None = Field(default=None, description='状态：pending/machining/outsourcing/completed')
    import_status: str | None = Field(default=None, description='导入状态')
    last_import_task_id: str | None = Field(default=None, description='最近导入任务ID')
    last_import_error: str | None = Field(default=None, description='最近导入错误')
    last_verified_at: datetime | None = Field(default=None, description='最近校验时间')
    nc_program_status: str | None = Field(default=None, description='NC校验快照状态')
    nc_program_status_label: str | None = Field(default=None, description='NC校验快照状态标签')
    nc_program_check_message: str | None = Field(default=None, description='NC校验说明')
    nc_program_missing_names: str | None = Field(default=None, description='缺失NC程序名称列表')
    nc_program_verified_at: datetime | None = Field(default=None, description='NC校验完成时间')
    nc_program_check_source: str | None = Field(default=None, description='NC校验来源')
    nc_program_check_version: str | None = Field(default=None, description='NC校验规则版本')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class PartQueryModel(PartModel):
    """
    零件管理不分页查询模型
    """

    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PartPageQueryModel(PartQueryModel):
    """
    零件管理分页查询模型
    """

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class PartMoldExportModel(BaseModel):
    """
    按模具导出零件模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int = Field(description='模具 ID')


class PartOutsourceBatchLaunchModel(BaseModel):
    """
    批量发起零件委外模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    part_ids: list[int] = Field(default_factory=list, description='需要发起委外的零件 ID 列表')


class DeletePartModel(BaseModel):
    """
    删除零件模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的零件 ID 列表')
