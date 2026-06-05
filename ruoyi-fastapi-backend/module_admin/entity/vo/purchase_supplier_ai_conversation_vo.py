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
    ui_artifact: dict | None = Field(default=None, description='Structured UI artifact')
    created_at: datetime | None = Field(default=None, description='Created time')


class ProcurementAiConversationSendMessageModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    content: str = Field(description='Message content')
    attachments: list[dict] = Field(default_factory=list, description='Attachments')


class ProcurementAiQuoteDraftConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: str | None = Field(default=None, description='External procurement order ID')
    confirmed: bool = Field(description='Whether to submit the parsed quote draft')


class ProcurementAiSupplierOrderConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    accepted: bool = Field(description='Whether supplier accepts the purchase order')
    reason: str | None = Field(default=None, description='Reject reason')


class ProcurementAiBuyerRejectModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reason: str | None = Field(default=None, description='Buyer reject reason')


class ProcurementAiBuyerConfirmResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    conversation: PurchaseSupplierAiConversationModel = Field(description='Updated AI conversation')
    order_no: str | None = Field(default=None, description='Created purchase order number')
    order_id: int | None = Field(default=None, description='Created purchase order ID')


class ProcurementAiActiveOrderSyncResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    active_order_ids: list[int] = Field(default_factory=list, description='Accepted unfinished order IDs')
    synced_conversation_ids: list[str] = Field(default_factory=list, description='Persisted conversation session IDs')
    closed_order_ids: list[int] = Field(default_factory=list, description='Orders marked closed for polling')
    accepted_order_ids: list[int] = Field(default_factory=list, description='Orders accepted from AI session sync')
    rejected_order_ids: list[int] = Field(default_factory=list, description='Orders rejected from AI session sync')
    refreshed_conversation_ids: list[str] = Field(default_factory=list, description='Refreshed existing conversation session IDs')
    last_synced_at: datetime | None = Field(default=None, description='Last sync time')
    has_active_orders: bool = Field(default=False, description='Whether supplier has accepted unfinished orders')


class ProcurementAiStatusCallbackModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    event_type: str | None = Field(default=None, description='External event type')
    status: str | None = Field(default=None, description='External procurement status')
    order_id: str | None = Field(default=None, description='External procurement order ID')
    external_order_id: str | None = Field(default=None, description='External business order ID')
    external_inquiry_id: str | None = Field(default=None, description='External inquiry/group no')
    request_key: str | None = Field(default=None, description='External request key')
    supplier_code: str | None = Field(default=None, description='Supplier code')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    delivery_due_at: datetime | None = Field(default=None, description='Delivery due date')
    total_amount: float | None = Field(default=None, description='Confirmed total amount')
    latest_quote: dict | None = Field(default=None, description='Latest quote payload')
    items: list[dict] = Field(default_factory=list, description='External order items')
    payload: dict | None = Field(default=None, description='Raw callback payload')


class ProcurementAiDecisionSyncResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_id: int | None = Field(default=None, description='Split group ID')
    group_no: str | None = Field(default=None, description='Split group no')
    order_id: int | None = Field(default=None, description='Created local purchase order ID')
    order_no: str | None = Field(default=None, description='Created local purchase order no')
    previous_status: str | None = Field(default=None, description='Previous local group status')
    current_status: str | None = Field(default=None, description='Current local group status')
    synced: bool = Field(default=False, description='Whether local state changed')
    external_status: str | None = Field(default=None, description='External status')
    message: str | None = Field(default=None, description='Sync message')
