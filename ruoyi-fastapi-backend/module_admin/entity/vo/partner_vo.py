from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartnerModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    partner_code: str | None = Field(default=None, description='partner code')
    partner_name: str | None = Field(default=None, description='partner name')
    partner_type: int | None = Field(default=None, description='partner type')
    category_name: str | None = Field(default=None, description='supplier category')
    region_name: str | None = Field(default=None, description='supplier region')
    priority: int | None = Field(default=None, description='supplier priority')
    contact_name: str | None = Field(default=None, description='contact name')
    contact_phone: str | None = Field(default=None, description='contact phone')
    payment_terms: str | None = Field(default=None, description='payment terms')
    status: str | None = Field(default=None, description='status')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=None, description='is deleted')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class PartnerQueryModel(PartnerModel):
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class PartnerPageQueryModel(PartnerQueryModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class DeletePartnerModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    ids: str = Field(description='partner ids')
