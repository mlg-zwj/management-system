from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignDensityModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description="Density ID")
    material_mark: str = Field(description="Material mark")
    density: Decimal = Field(description="Density")
    created_at: datetime | None = Field(default=None, description="Created at")
    updated_at: datetime | None = Field(default=None, description="Updated at")


class DesignDensityQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_mark: str | None = Field(default=None, description="Material mark")
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class DesignDensitySaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_mark: str = Field(description="Material mark")
    density: Decimal = Field(description="Density")

