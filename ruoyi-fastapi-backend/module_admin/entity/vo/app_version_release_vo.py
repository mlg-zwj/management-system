from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AppVersionCheckQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    app_code: str = Field(description='应用标识')
    platform: str = Field(description='平台 android / ios')
    current_version_code: int = Field(description='当前安装版本整数码')
    current_version_name: str | None = Field(default=None, description='当前安装版本名')


class AppVersionCheckResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    has_update: bool = Field(description='是否有更新')
    app_code: str = Field(description='应用标识')
    platform: str = Field(description='平台')
    latest_version_name: str | None = Field(default=None, description='最新版本名称')
    latest_version_code: int | None = Field(default=None, description='最新版本整数码')
    release_notes: str | None = Field(default=None, description='更新说明')
    published_at: datetime | None = Field(default=None, description='发布时间')
    download_url: str | None = Field(default=None, description='Android 下载地址')
    install_url: str | None = Field(default=None, description='iOS 安装地址')
