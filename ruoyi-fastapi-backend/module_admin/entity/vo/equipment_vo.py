from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class EquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    equipment_code: str | None = Field(default=None, description='设备编号')
    category: str | None = Field(default=None, description='类别')
    equipment_name: str | None = Field(default=None, description='设备名称')
    production_capacity: str | None = Field(default=None, description='产能')
    brand: str | None = Field(default=None, description='品牌')
    system_software: str | None = Field(default=None, description='系统软件')
    travel_range: str | None = Field(default=None, description='机台行程')
    model: str | None = Field(default=None, description='设备型号')
    department: str | None = Field(default=None, description='使用部门')
    status: int | None = Field(default=None, description='状态：1-正常，2-维修，3-报废')
    commission_year_month: str | None = Field(default=None, description='启用年月')
    machining_accuracy: str | None = Field(default=None, description='加工精度')
    machining_range: str | None = Field(default=None, description='可加工范围')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    remark: str | None = Field(default=None, description='备注')
    is_deleted: int | None = Field(default=None, description='软删除标记')


class EquipmentQueryModel(EquipmentModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class EquipmentPageQueryModel(EquipmentQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class EquipmentExportModel(EquipmentPageQueryModel):
    export_scope: str | None = Field(default='all', description='导出范围：page-按页，selected-选中，all-全部')
    ids: str | None = Field(default=None, description='选中的ID列表')


class DeleteEquipmentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的主资源ID列表')
