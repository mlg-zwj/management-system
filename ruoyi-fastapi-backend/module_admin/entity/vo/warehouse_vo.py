from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class WarehouseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int | None = Field(default=None, description='主键')
    warehouse_no: str | None = Field(default=None, description='仓库编号')
    warehouse_name: str | None = Field(default=None, description='仓库名称')
    warehouse_type: int | None = Field(default=1, description='仓库类型')
    location: str | None = Field(default=None, description='仓库位置')
    manager_id: int | None = Field(default=None, description='负责人ID')
    manager_name: str | None = Field(default=None, description='负责人姓名')
    phone: str | None = Field(default=None, description='联系电话')
    status: int | None = Field(default=1, description='状态')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')


class WarehouseQueryModel(WarehouseModel):
    warehouse_type: int | None = Field(default=None, description='仓库类型')
    status: int | None = Field(default=None, description='状态')
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class WarehousePageQueryModel(WarehouseQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteWarehouseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)
    ids: str = Field(description='需要删除的仓库ID列表')
