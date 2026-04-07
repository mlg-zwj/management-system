from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class SkillModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    name: str | None = None
    source: str | None = None
    lastmodified: datetime | None = None


class SkillQueryModel(SkillModel):
    begin_time: str | None = None
    end_time: str | None = None


class SkillPageQueryModel(SkillQueryModel):
    page_num: int = 1
    page_size: int = 10


class DeleteSkillModel(BaseModel):
    ids: str
