from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='??')
    material_no: str | None = Field(default=None, description='????')
    material_name: str | None = Field(default=None, description='????')
    category: str | None = Field(default=None, description='????????')
    material_type: str | None = Field(default=None, description='????')
    material_category: str | None = Field(default=None, description='????')
    inventory_mode: str | None = Field(default=None, description='??????')
    is_standard: int | None = Field(default=1, description='???????')
    dimension_control_mode: str | None = Field(default=None, description='??????')
    density: Decimal | None = Field(default=None, description='??')
    specification: str | None = Field(default=None, description='????')
    unit: str | None = Field(default=None, description='????')
    unit_price: Decimal | None = Field(default=None, description='??')
    stock_quantity: Decimal | None = Field(default=0, description='????')
    safety_stock: Decimal | None = Field(default=0, description='????')
    supplier_id: int | None = Field(default=None, description='?????ID')
    supplier_name: str | None = Field(default=None, description='???????')
    remark: str | None = Field(default=None, description='??')
    created_by: int | None = Field(default=None, description='???')
    created_at: datetime | None = Field(default=None, description='????')
    updated_at: datetime | None = Field(default=None, description='????')
    is_deleted: int | None = Field(default=0, description='?????')


class MaterialQueryModel(MaterialModel):
    begin_time: str | None = Field(default=None, description='????')
    end_time: str | None = Field(default=None, description='????')


class MaterialPageQueryModel(MaterialQueryModel):
    page_num: int = Field(default=1, description='????')
    page_size: int = Field(default=10, description='?????')


class DeleteMaterialModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='???????ID??')
