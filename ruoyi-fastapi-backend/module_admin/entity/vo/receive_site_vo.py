from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ReceiveSiteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    site_code: str | None = Field(default=None, description='site code')
    site_name: str | None = Field(default=None, description='site name')
    site_type: str | None = Field(default=None, description='site type')
    ref_id: int | None = Field(default=None, description='business reference id')
    province_code: str | None = Field(default=None, description='province code')
    city_code: str | None = Field(default=None, description='city code')
    district_code: str | None = Field(default=None, description='district code')
    address: str | None = Field(default=None, description='detail address')
    contact_name: str | None = Field(default=None, description='contact name')
    contact_phone: str | None = Field(default=None, description='contact phone')
    status: str | None = Field(default='active', description='status')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=None, description='is deleted')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class ReceiveSitePageQueryModel(ReceiveSiteModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class SupplierReceiveSitePriorityModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    supplier_id: int | None = Field(default=None, description='supplier id')
    receive_site_id: int | None = Field(default=None, description='receive site id')
    priority_level: int = Field(default=9, description='priority level')
    priority_type: str | None = Field(default=None, description='priority type')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=None, description='is deleted')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class SupplierReceiveSitePriorityPageQueryModel(SupplierReceiveSitePriorityModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')
