from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


def _coerce_operation_text(value: Any) -> Any:
    if value is None:
        return None
    return str(value).strip()


class WorkshopVirtualInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_system: str = Field(default='mold-scheduling', description='source system')
    biz_event_id: str = Field(description='idempotent business event id')
    work_order_no: str = Field(description='work order no')
    part_no: str = Field(description='part no')
    part_name: str | None = Field(default=None, description='part name')
    mold_id: int | None = Field(default=None, description='mold id')
    mold_no: str | None = Field(default=None, description='mold no')
    operation_id: str = Field(description='completed operation id')
    operation_no: str | None = Field(default=None, description='completed operation no')
    operation_name: str | None = Field(default=None, description='completed operation name')
    equipment_id: int | None = Field(default=None, description='equipment id')
    equipment_code: str | None = Field(default=None, description='equipment code')
    equipment_name: str | None = Field(default=None, description='equipment name')
    batch_no: str | None = Field(default=None, description='batch no')
    quantity: float = Field(description='inbound quantity')
    callback_ref: str | None = Field(default=None, description='cross system callback ref')
    operator_name: str | None = Field(default=None, description='operator name')
    event_time: datetime | None = Field(default=None, description='event time')
    remark: str | None = Field(default=None, description='remark')

    @field_validator('operation_id', mode='before')
    @classmethod
    def validate_operation_id(cls, value: Any) -> Any:
        return _coerce_operation_text(value)


class WorkshopVirtualOutboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_system: str = Field(default='mold-scheduling', description='source system')
    biz_event_id: str = Field(description='idempotent business event id')
    work_order_no: str = Field(description='work order no')
    part_no: str = Field(description='part no')
    part_name: str | None = Field(default=None, description='part name')
    source_operation_id: str = Field(description='source operation id')
    source_operation_no: str | None = Field(default=None, description='source operation no')
    source_operation_name: str | None = Field(default=None, description='source operation name')
    target_operation_id: str = Field(description='target operation id')
    target_operation_no: str | None = Field(default=None, description='target operation no')
    target_operation_name: str | None = Field(default=None, description='target operation name')
    target_equipment_id: int | None = Field(default=None, description='target equipment id')
    target_equipment_code: str | None = Field(default=None, description='target equipment code')
    target_equipment_name: str | None = Field(default=None, description='target equipment name')
    quantity: float = Field(description='outbound quantity')
    callback_ref: str | None = Field(default=None, description='cross system callback ref')
    operator_name: str | None = Field(default=None, description='operator name')
    event_time: datetime | None = Field(default=None, description='event time')
    remark: str | None = Field(default=None, description='remark')

    @field_validator('source_operation_id', 'target_operation_id', mode='before')
    @classmethod
    def validate_operation_ids(cls, value: Any) -> Any:
        return _coerce_operation_text(value)


class WorkshopVirtualInventoryQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')
    inventory_no: str | None = Field(default=None, description='inventory no')
    work_order_no: str | None = Field(default=None, description='work order no')
    mold_no: str | None = Field(default=None, description='mold no')
    part_no: str | None = Field(default=None, description='part no')
    operation_id: str | None = Field(default=None, description='operation id')
    source_operation_id: str | None = Field(default=None, description='source operation id')
    target_operation_id: str | None = Field(default=None, description='target operation id')
    equipment_code: str | None = Field(default=None, description='equipment code')
    status: str | None = Field(default=None, description='status')
    callback_ref: str | None = Field(default=None, description='callback ref')
    biz_event_id: str | None = Field(default=None, description='business event id')
    begin_time: datetime | None = Field(default=None, description='begin time')
    end_time: datetime | None = Field(default=None, description='end time')

    @field_validator('operation_id', 'source_operation_id', 'target_operation_id', mode='before')
    @classmethod
    def validate_operation_filters(cls, value: Any) -> Any:
        return _coerce_operation_text(value)


class WorkshopVirtualFlowQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')
    inventory_id: int | None = Field(default=None, description='inventory id')
    inventory_no: str | None = Field(default=None, description='inventory no')
    callback_ref: str | None = Field(default=None, description='callback ref')
    business_type: str | None = Field(default=None, description='business type')


class WorkshopVirtualInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int | None = None
    inventory_no: str | None = None
    location_no: str | None = None
    location_name: str | None = None
    work_order_no: str | None = None
    quantity: float | None = None
    original_quantity: float | None = None
    available_quantity: float | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    operation_id: str | None = None
    operation_no: str | None = None
    operation_name: str | None = None
    equipment_id: int | None = None
    equipment_code: str | None = None
    equipment_name: str | None = None
    batch_no: str | None = None
    callback_ref: str | None = None
    source_system: str | None = None
    biz_event_id: str | None = None
    source_operation_id: str | None = None
    source_operation_name: str | None = None
    target_operation_id: str | None = None
    target_operation_name: str | None = None
    operation_snapshot_json: dict[str, Any] | list[Any] | None = None
    inbound_time: datetime | None = None
    last_outbound_time: datetime | None = None
    status: str | None = None
    status_label: str | None = None
    remark: str | None = None
    created_at: datetime | None = None

    @field_validator('operation_id', 'source_operation_id', 'target_operation_id', mode='before')
    @classmethod
    def validate_operation_ids(cls, value: Any) -> Any:
        return _coerce_operation_text(value)


class WorkshopVirtualFlowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int | None = None
    flow_no: str | None = None
    flow_type: str | None = None
    business_type: str | None = None
    business_type_label: str | None = None
    source_event_key: str | None = None
    callback_ref: str | None = None
    inventory_type: str | None = None
    inventory_id: int | None = None
    inventory_no: str | None = None
    quantity: float | None = None
    before_quantity: float | None = None
    after_quantity: float | None = None
    source_system: str | None = None
    source_order_no: str | None = None
    source_operation_id: str | None = None
    source_operation_name: str | None = None
    target_operation_id: str | None = None
    target_operation_name: str | None = None
    operation_snapshot_json: dict[str, Any] | list[Any] | None = None
    callback_status: str | None = None
    callback_error: str | None = None
    remark: str | None = None
    created_at: datetime | None = None

    @field_validator('source_operation_id', 'target_operation_id', mode='before')
    @classmethod
    def validate_operation_ids(cls, value: Any) -> Any:
        return _coerce_operation_text(value)
