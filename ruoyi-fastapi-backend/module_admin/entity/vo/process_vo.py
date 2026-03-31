from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class ProcessModel(BaseModel):
    """
    工艺表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    process_no: str | None = Field(default=None, description='工艺编号')
    process_name: str | None = Field(default=None, description='工艺名称')
    description: str | None = Field(default=None, description='工艺描述')
    is_standard: int | None = Field(default=0, description='是否标准工艺')
    version: str | None = Field(default=None, description='工艺版本')
    total_hours: Decimal | None = Field(default=None, description='总工时')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')

class ProcessQueryModel(ProcessModel):
    """
    工艺管理不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')

class ProcessPageQueryModel(ProcessQueryModel):
    """
    工艺管理分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')

class DeleteProcessModel(BaseModel):
    """
    删除工艺模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的工艺ID列表')
