from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class UnitModel(BaseModel):
    """
    往来单位表对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    unit_code: str | None = Field(default=None, description='单位编码')
    unit_name: str | None = Field(default=None, description='单位名称')
    unit_type: int | None = Field(default=None, description='单位类型：1-客户，2-供应商，3-委外')
    contact_name: str | None = Field(default=None, description='联系人')
    contact_phone: str | None = Field(default=None, description='联系电话')
    payment_terms: str | None = Field(default=None, description='付款条件')
    status: str | None = Field(default=None, description='状态')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='是否删除')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')


class UnitQueryModel(UnitModel):
    """
    往来单位管理不分页查询模型
    """
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class UnitPageQueryModel(UnitQueryModel):
    """
    往来单位管理分页查询模型
    """
    page_num: int = Field(default=1, description='页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteUnitModel(BaseModel):
    """
    删除往来单位模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的单位ID列表')
