from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


MessageSource = Literal[
    'notice',
    'todo',
    'purchase_request',
    'purchase_order',
    'material_inbound',
    'bom_pending_purchase',
    'purchase_price_approval',
]


class MessageCenterItemModel(BaseModel):
    """Unified message center row."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    message_source: MessageSource = Field(default='notice', description='Message source')
    message_id: int = Field(description='Message ID')
    title: str = Field(description='Message title')
    content: str | None = Field(default=None, description='Message content')
    content_preview: str | None = Field(default=None, description='Message preview')
    message_type: str = Field(description='Message type')
    message_type_label: str = Field(description='Message type label')
    notice_type: str | None = Field(default=None, description='Original notice type')
    business_type: str | None = Field(default=None, description='Business type')
    business_id: int | None = Field(default=None, description='Business ID')
    business_no: str | None = Field(default=None, description='Business no')
    module_name: str | None = Field(default=None, description='Module name')
    operation_type: str | None = Field(default=None, description='Operation type')
    operation_type_label: str | None = Field(default=None, description='Operation type label')
    operator_name: str | None = Field(default=None, description='Operator name')
    operation_status: str | None = Field(default=None, description='Operation status')
    operation_status_label: str | None = Field(default=None, description='Operation status label')
    action_code: str | None = Field(default=None, description='Action code')
    route_path: str | None = Field(default=None, description='Route path')
    route_query: dict[str, Any] | None = Field(default=None, description='Route query')
    action_label: str | None = Field(default=None, description='Action label')
    supports_read: bool = Field(default=True, description='Supports read operation')
    read_flag: bool = Field(default=False, description='Read flag')
    read_time: datetime | None = Field(default=None, description='Read time')
    create_by: str | None = Field(default=None, description='Created by')
    create_time: datetime | None = Field(default=None, description='Created time')
    status: str | None = Field(default=None, description='Status')
    remark: str | None = Field(default=None, description='Remark')


class MessageCenterPageQueryModel(BaseModel):
    """Message center page query."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')
    keyword: str | None = Field(default=None, description='Keyword')
    message_type: str | None = Field(default=None, description='Message type')
    read_status: Literal['all', 'read', 'unread'] | None = Field(default='all', description='Read status')


class MessageCenterDetailQueryModel(BaseModel):
    """Message center detail query."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    message_source: MessageSource = Field(default='notice', description='Message source')
    message_id: int = Field(description='Message ID')


class MessageCenterReadModel(MessageCenterDetailQueryModel):
    """Message center read payload."""


class MessageCenterDeleteModel(BaseModel):
    """Message center hard delete payload."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str = Field(description='Notice message IDs to hard delete')
