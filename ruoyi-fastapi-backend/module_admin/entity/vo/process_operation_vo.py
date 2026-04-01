from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class ProcessOperationModel(BaseModel):
    """
    工艺-工序关联表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    process_id: int | None = Field(default=None, description='工艺ID')
    operation_id: int | None = Field(default=None, description='工序ID')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    sequence: int | None = Field(default=0, description='工序顺序')
    hours: Decimal | None = Field(default=None, description='工时(小时)')
    is_outsourceable: int | None = Field(default=0, description='是否可委外')
    workstation: str | None = Field(default=None, description='工作中心/工位')
    equipment_type_id: int | None = Field(default=None, description='设备类型ID')
    jigs_tools: str | None = Field(default=None, description='工装夹具')
    quality_std: str | None = Field(default=None, description='质量标准')
    description: str | None = Field(default=None, description='描述')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')

class ProcessOperationCreateModel(BaseModel):
    """
    创建工艺-工序关联模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    process_id: int = Field(description='工艺ID')
    operation_id: int = Field(description='工序ID')
    sequence: int | None = Field(default=0, description='工序顺序')
    hours: Decimal | None = Field(default=None, description='工时(小时)')
    is_outsourceable: int | None = Field(default=0, description='是否可委外')
    workstation: str | None = Field(default=None, description='工作中心/工位')
    equipment_type_id: int | None = Field(default=None, description='设备类型ID')
    jigs_tools: str | None = Field(default=None, description='工装夹具')
    quality_std: str | None = Field(default=None, description='质量标准')
    description: str | None = Field(default=None, description='描述')
