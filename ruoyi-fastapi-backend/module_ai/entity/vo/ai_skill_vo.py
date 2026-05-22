from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from pydantic_validation_decorator import NotBlank, Size


class AiSkillModel(BaseModel):
    """
    AI skill model.
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    skill_id: int | None = Field(default=None, description='技能主键')
    skill_name: str | None = Field(default=None, description='技能名称')
    skill_code: str | None = Field(default=None, description='技能编码')
    skill_type: str | None = Field(default='builtin', description='技能类型')
    skill_sort: int | None = Field(default=0, description='显示顺序')
    description: str | None = Field(default=None, description='技能描述')
    trigger_hint: str | None = Field(default=None, description='触发提示')
    confirm_required: Literal['Y', 'N'] | None = Field(default='Y', description='写操作是否需要确认')
    builtin_flag: Literal['Y', 'N'] | None = Field(default='N', description='是否内置技能')
    allowed_tables: str | None = Field(default=None, description='允许访问的数据表')
    status: Literal['0', '1'] | None = Field(default='0', description='技能状态')
    user_id: int | None = Field(default=None, description='用户ID')
    dept_id: int | None = Field(default=None, description='部门ID')
    create_by: str | None = Field(default=None, description='创建者')
    create_time: datetime | None = Field(default=None, description='创建时间')
    update_by: str | None = Field(default=None, description='更新者')
    update_time: datetime | None = Field(default=None, description='更新时间')
    remark: str | None = Field(default=None, description='备注')

    @NotBlank(field_name='skill_name', message='技能名称不能为空')
    @Size(field_name='skill_name', min_length=0, max_length=100, message='技能名称长度不能超过100个字符')
    def get_skill_name(self) -> str | None:
        return self.skill_name

    @NotBlank(field_name='skill_code', message='技能编码不能为空')
    @Size(field_name='skill_code', min_length=0, max_length=100, message='技能编码长度不能超过100个字符')
    def get_skill_code(self) -> str | None:
        return self.skill_code


class AiSkillPageQueryModel(AiSkillModel):
    """
    AI skill page query model.
    """

    page_num: int = Field(default=1, description='当前页')
    page_size: int = Field(default=10, description='每页条数')


class DeleteAiSkillModel(BaseModel):
    """
    Delete AI skills model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    skill_ids: str = Field(description='技能ID集合')


class AiSkillToolModel(BaseModel):
    """
    AI skill tool model.
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    skill_code: str = Field(description='技能编码')
    tool_code: str = Field(description='工具编码')
    tool_name: str | None = Field(default=None, description='工具名称')
    display_name: str | None = Field(default=None, description='工具中文注解')
    description: str | None = Field(default=None, description='工具说明')
    status: Literal['0', '1'] = Field(default='0', description='状态（0启用 1停用）')
    enabled: bool = Field(default=True, description='是否启用')
    builtin_flag: Literal['Y', 'N'] = Field(default='Y', description='是否内置工具')
    tool_schema: dict[str, Any] | None = Field(default=None, alias='schema', description='工具参数Schema')


class AiSkillToolStatusModel(BaseModel):
    """
    AI skill tool status update model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    status: Literal['0', '1'] = Field(description='状态（0启用 1停用）')
