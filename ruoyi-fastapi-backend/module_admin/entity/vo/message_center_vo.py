from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MessageCenterItemModel(BaseModel):
    """
    统一消息中心项模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    message_source: Literal[
        'notice', 'todo', 'purchase_request', 'purchase_order', 'material_inbound', 'bom_pending_purchase'
    ] = Field(
        default='notice', description='消息来源'
    )
    message_id: int = Field(description='消息ID')
    title: str = Field(description='消息标题')
    content: str | None = Field(default=None, description='消息内容')
    content_preview: str | None = Field(default=None, description='消息摘要')
    message_type: str = Field(description='消息类型')
    message_type_label: str = Field(description='消息类型文案')
    notice_type: str | None = Field(default=None, description='原始通知类型')
    business_type: str | None = Field(default=None, description='业务类型')
    business_id: int | None = Field(default=None, description='业务ID')
    business_no: str | None = Field(default=None, description='业务单号')
    module_name: str | None = Field(default=None, description='业务模块')
    operation_type: str | None = Field(default=None, description='操作类型编码')
    operation_type_label: str | None = Field(default=None, description='操作类型文案')
    operator_name: str | None = Field(default=None, description='操作人员')
    operation_status: str | None = Field(default=None, description='业务状态编码')
    operation_status_label: str | None = Field(default=None, description='业务状态文案')
    action_code: str | None = Field(default=None, description='可执行动作编码')
    route_path: str | None = Field(default=None, description='跳转路径')
    route_query: dict[str, Any] | None = Field(default=None, description='跳转参数')
    action_label: str | None = Field(default=None, description='动作文案')
    supports_read: bool = Field(default=True, description='是否支持已读操作')
    read_flag: bool = Field(default=False, description='是否已读')
    read_time: datetime | None = Field(default=None, description='已读时间')
    create_by: str | None = Field(default=None, description='创建人')
    create_time: datetime | None = Field(default=None, description='创建时间')
    status: str | None = Field(default=None, description='状态')
    remark: str | None = Field(default=None, description='备注')


class MessageCenterPageQueryModel(BaseModel):
    """
    消息中心分页查询模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')
    keyword: str | None = Field(default=None, description='关键字')
    message_type: str | None = Field(default=None, description='消息类型')
    read_status: Literal['all', 'read', 'unread'] | None = Field(default='all', description='已读状态')


class MessageCenterDetailQueryModel(BaseModel):
    """
    消息中心详情查询模型
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    message_source: Literal[
        'notice', 'todo', 'purchase_request', 'purchase_order', 'material_inbound', 'bom_pending_purchase'
    ] = Field(
        default='notice', description='消息来源'
    )
    message_id: int = Field(description='消息ID')


class MessageCenterReadModel(MessageCenterDetailQueryModel):
    """
    消息中心已读模型
    """
