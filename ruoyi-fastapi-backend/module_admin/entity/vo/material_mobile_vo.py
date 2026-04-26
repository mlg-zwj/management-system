from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MobileMaterialOptionQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='search keyword')
    limit: int = Field(default=20, description='result limit')
    partner_id: int | None = Field(default=None, description='partner id')


class MobileBatchOptionQueryModel(MobileMaterialOptionQueryModel):
    warehouse: str | None = Field(default=None, description='warehouse name')
    material_id: int | None = Field(default=None, description='material id')


class MobileRecentRecordQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    limit: int = Field(default=10, description='recent record limit')


class MobileMaterialInboundDetailSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_id: int | None = Field(default=None, description='material id')
    order_id: int | None = Field(default=None, description='purchase order id')
    order_no: str | None = Field(default=None, description='purchase order no')
    order_detail_id: int | None = Field(default=None, description='purchase order detail id')
    supplier_delivery_id: int | None = Field(default=None, description='supplier delivery id')
    supplier_delivery_detail_id: int | None = Field(default=None, description='supplier delivery detail id')
    inbound_quantity: float = Field(description='inbound quantity')
    unit_price: float | None = Field(default=None, description='unit price')
    remark: str | None = Field(default=None, description='remark')


class MobileMaterialInboundSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    warehouse: str = Field(description='inbound warehouse')
    inbound_date: str | None = Field(default=None, description='inbound date')
    partner_id: int | None = Field(default=None, description='partner id')
    partner_name: str | None = Field(default=None, description='partner name')
    remark: str | None = Field(default=None, description='remark')
    detail_list: list[MobileMaterialInboundDetailSaveModel] = Field(default_factory=list, description='inbound details')


class MobileMaterialOutboundDetailSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    batch_id: int = Field(description='batch id')
    outbound_quantity: float = Field(description='outbound quantity')
    remark: str | None = Field(default=None, description='remark')


class MobileMaterialOutboundSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    warehouse: str = Field(description='outbound warehouse')
    outbound_date: str | None = Field(default=None, description='outbound date')
    purpose: str | None = Field(default=None, description='outbound purpose')
    remark: str | None = Field(default=None, description='remark')
    detail_list: list[MobileMaterialOutboundDetailSaveModel] = Field(default_factory=list, description='outbound details')
