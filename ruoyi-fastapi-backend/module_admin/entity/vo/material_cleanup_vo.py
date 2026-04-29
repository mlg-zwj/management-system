from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialCleanupQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str | None = Field(default=None, description='候选物料ID列表')


class MaterialCleanupExecuteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_ids: list[int] = Field(default_factory=list, description='待清理物料ID列表')
