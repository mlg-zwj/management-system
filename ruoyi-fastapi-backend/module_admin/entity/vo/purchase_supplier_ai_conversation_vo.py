from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseSupplierAiConversationResolveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    biz_stage: str = Field(default='order', description='Business stage: decision/order/direct_order')
    group_id: int | None = Field(default=None, description='Purchase decision split group ID')
    order_id: int | None = Field(default=None, description='Purchase order ID')
    supplier_id: int | None = Field(default=None, description='Supplier partner ID')


class PurchaseSupplierAiConversationPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')
    keyword: str | None = Field(default=None, description='Order/supplier keyword')
    biz_stage: str | None = Field(default=None, description='Business stage')
    status: str | None = Field(default=None, description='External procurement order status')
    order_id: int | None = Field(default=None, description='Purchase order ID')
    group_id: int | None = Field(default=None, description='Purchase decision split group ID')
    supplier_id: int | None = Field(default=None, description='Supplier partner ID')


class PurchaseSupplierAiConversationStatusModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    status: str = Field(description='External status')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseSupplierAiConversationModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = Field(default=None, description='External session ID')
    biz_stage: str | None = Field(default=None, description='Business stage')
    group_id: int | None = Field(default=None, description='Split group ID')
    group_no: str | None = Field(default=None, description='Split group no')
    order_id: int | None = Field(default=None, description='Local purchase order ID')
    order_no: str | None = Field(default=None, description='Local purchase order no')
    supplier_id: int | None = Field(default=None, description='Supplier partner ID')
    supplier_code: str | None = Field(default=None, description='Supplier code')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    external_provider: str | None = Field(default='aiduihua', description='External provider')
    external_session_id: str | None = Field(default=None, description='External session ID')
    external_order_id: str | None = Field(default=None, description='External procurement order ID')
    external_inquiry_id: str | None = Field(default=None, description='External inquiry ID')
    request_key: str | None = Field(default=None, description='External request key')
    status: str | None = Field(default=None, description='External procurement status')
    last_message_at: datetime | None = Field(default=None, description='Last message time')
    last_message_preview: str | None = Field(default=None, description='Last message preview')
    unread_count_buyer: int | None = Field(default=0, description='Buyer unread count')
    unread_count_supplier: int | None = Field(default=0, description='Supplier unread count')
    remark: str | None = Field(default=None, description='Remark')
    created_at: datetime | None = Field(default=None, description='Created time')
    updated_at: datetime | None = Field(default=None, description='Updated time')


class ProcurementAiConversationMessageModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = Field(default=None, description='Message/event ID')
    role: str | None = Field(default=None, description='Role')
    sender_name: str | None = Field(default=None, description='Sender name')
    content: str | None = Field(default=None, description='Content')
    attachments: list[dict] = Field(default_factory=list, description='Attachments')
    created_at: datetime | None = Field(default=None, description='Created time')


class ProcurementAiConversationSendMessageModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    content: str = Field(description='Message content')
    attachments: list[dict] = Field(default_factory=list, description='Attachments')
