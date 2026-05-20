from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class SupplierSplitCategoryConfigModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_name: str | None = Field(default=None, description='supplier name')
    material_category: str | None = Field(default=None, description='material category')
    category_name: str | None = Field(default=None, description='category name')
    enabled: int | None = Field(default=1, description='enabled')
    priority_no: int | None = Field(default=None, description='priority no')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=None, description='is deleted')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class SupplierSplitCategoryConfigPageQueryModel(SupplierSplitCategoryConfigModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')
