from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartStatusQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str = Field(description='Mold no')
    part_no: str = Field(description='Part no')
    project_no: str | None = Field(default=None, description='Project no')


class PartProcessingQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_no: str = Field(min_length=1, description='Mold no')
    part_no: str = Field(min_length=1, description='Part no')
    project_no: str | None = Field(default=None, description='Project no')
