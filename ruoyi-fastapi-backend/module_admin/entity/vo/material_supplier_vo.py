from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialSupplierModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    material_id: int | None = Field(default=None, description='material id')
    material_requirement_id: int | None = Field(default=None, description='material requirement id')
    material_no: str | None = Field(default=None, description='material no')
    material_name: str | None = Field(default=None, description='material name')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_name: str | None = Field(default=None, description='supplier name')
    is_default: int | None = Field(default=0, description='is default supplier')
    priority: int | None = Field(default=100, description='priority')
    unit_price: Decimal | None = Field(default=None, description='purchase unit price')
    lead_days: int | None = Field(default=None, description='lead days')
    min_order_qty: Decimal | None = Field(default=None, description='min order quantity')
    status: str | None = Field(default='active', description='status')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class MaterialSupplierQueryModel(MaterialSupplierModel):
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class MaterialSupplierPageQueryModel(MaterialSupplierQueryModel):
    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class DeleteMaterialSupplierModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='material supplier ids')
