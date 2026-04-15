from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OperationModel(BaseModel):
    """
    工序主数据表对应 Pydantic 模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    operation_id: int | None = Field(default=None, description='主键别名')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    process_id: str | None = Field(default=None, description='工艺编号')
    hours: Decimal | None = Field(default=None, description='默认工时(小时)')
    price_per_hour: Decimal | None = Field(default=None, description='价格/小时')
    is_outsourceable: int | None = Field(default=0, description='是否可外协（0否 1是）')
    workstation: str | None = Field(default=None, description='工位/工作站')
    equipment_code: str | None = Field(default=None, description='主资源编号')
    requires_program_sheet: int | None = Field(default=0, description='是否要求程序单（0否 1是）')
    supports_face_detail: int | None = Field(default=0, description='是否支持按面配置（0否 1是）')
    requires_face_detail: int | None = Field(default=0, description='是否必须按面配置（0否 1是）')
    program_sheet_type: str | None = Field(default=None, description='程序单类型')
    program_check_mode: str | None = Field(default=None, description='程序单校验模式')
    quality_std: str | None = Field(default=None, description='质量标准')
    description: str | None = Field(default=None, description='工序描述')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class OperationQueryModel(OperationModel):
    """
    工序管理不分页查询模型
    """

    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class OperationPageQueryModel(OperationQueryModel):
    """
    工序管理分页查询模型
    """

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteOperationModel(BaseModel):
    """
    删除工序模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的工序 ID 列表')
