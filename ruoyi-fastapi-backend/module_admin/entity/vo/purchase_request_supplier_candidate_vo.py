from datetime import date

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRequestSupplierMatchRuleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    material_category: str | None = Field(default=None, description='Material category')
    material_id: int | None = Field(default=None, description='Material ID')
    priority: int | None = Field(default=None, description='Priority')
    keyword_text: str | None = Field(default=None, description='Keyword text')
    is_exact: int | None = Field(default=None, description='Is exact keyword match')
    start_date: date | None = Field(default=None, description='Rule start date')
    end_date: date | None = Field(default=None, description='Rule end date')
    force_split: int | None = Field(default=None, description='Force split flag')
    category_name: str | None = Field(default=None, description='Formal category name')
    match_scope: str | None = Field(default=None, description='Keyword match scope')
    group_prefix: str | None = Field(default=None, description='Split group prefix')
    legacy_category_name: str | None = Field(default=None, description='Legacy category name')
    source_system: str | None = Field(default=None, description='Source system')
    source_rule_id: int | None = Field(default=None, description='Source rule ID')
    status: str | None = Field(default=None, description='Status')
    remark: str | None = Field(default=None, description='Remark')

