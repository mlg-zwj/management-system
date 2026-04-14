from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from exceptions.exception import ModelValidatorException


class UserWorkTimeModel(BaseModel):
    """
    人员工作时间对应 pydantic 模型
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    user_id: int | None = Field(default=None, description='用户ID')
    work_date: date | None = Field(default=None, description='工作日期')
    end_date: date | None = Field(default=None, description='结束日期，跨天夜班时使用')
    start_time: time | None = Field(default=None, description='开始时间')
    end_time: time | None = Field(default=None, description='结束时间')
    shift_type: str | None = Field(default=None, description='班次类型')
    status: str | None = Field(default='0', description='状态（0正常 1停用）')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=0, description='软删除标记')

    @model_validator(mode='after')
    def validate_time_range(self) -> 'UserWorkTimeModel':
        if (
            self.start_time
            and self.end_time
            and self.start_time >= self.end_time
            and (not self.end_date or self.end_date == self.work_date)
        ):
            raise ModelValidatorException(message='开始时间必须早于结束时间')
        if self.work_date and self.end_date and self.end_date < self.work_date:
            raise ModelValidatorException(message='结束日期不能早于工作日期')
        return self


class UserWorkTimeQueryModel(UserWorkTimeModel):
    """
    人员工作时间查询模型
    """

    begin_date: date | None = Field(default=None, description='开始日期')
    end_date: date | None = Field(default=None, description='结束日期')


class UserWorkTimePageQueryModel(UserWorkTimeQueryModel):
    """
    人员工作时间分页查询模型
    """

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteUserWorkTimeModel(BaseModel):
    """
    删除人员工作时间模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='需要删除的人员工作时间ID列表')
