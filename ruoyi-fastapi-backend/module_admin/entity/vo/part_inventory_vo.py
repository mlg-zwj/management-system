from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PartInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='primary key')
    inventory_no: str | None = Field(default=None, description='inventory no')
    inventory_type: str | None = Field(default=None, description='semi_finished/finished')
    inventory_type_label: str | None = Field(default=None, description='inventory type label')
    warehouse_id: int | None = Field(default=None, description='warehouse id')
    warehouse_no: str | None = Field(default=None, description='warehouse no')
    warehouse_name: str | None = Field(default=None, description='warehouse name')
    project_no: str | None = Field(default=None, description='project no')
    mold_id: int | None = Field(default=None, description='mold id')
    mold_no: str | None = Field(default=None, description='mold no')
    mold_name: str | None = Field(default=None, description='mold name')
    part_id: int | None = Field(default=None, description='part id')
    part_no: str | None = Field(default=None, description='part no')
    part_name: str | None = Field(default=None, description='part name')
    quantity: float | None = Field(default=None, description='quantity')
    unit: str | None = Field(default=None, description='unit')
    completed_operation_text: str | None = Field(default=None, description='completed operation text')
    completed_operation_json: list[dict[str, Any]] | dict[str, Any] | None = Field(default=None)
    pending_operation_json: list[dict[str, Any]] | dict[str, Any] | None = Field(default=None)
    outsource_operation_json: list[dict[str, Any]] | dict[str, Any] | None = Field(default=None)
    next_operation_id: str | None = Field(default=None, description='next operation id')
    next_operation_name: str | None = Field(default=None, description='next operation name')
    next_operation_mode: str | None = Field(default=None, description='next operation mode')
    stage_remark: str | None = Field(default=None, description='stage remark')
    delivery_no: str | None = Field(default=None, description='delivery no')
    source_type: str | None = Field(default=None, description='source type')
    source_type_label: str | None = Field(default=None, description='source type label')
    source_no: str | None = Field(default=None, description='source no')
    status: str | None = Field(default=None, description='legacy quality status')
    status_label: str | None = Field(default=None, description='legacy quality status label')
    inventory_status: str | None = Field(default=None, description='inventory status')
    inventory_status_label: str | None = Field(default=None, description='inventory status label')
    quality_status: str | None = Field(default=None, description='quality status')
    quality_status_label: str | None = Field(default=None, description='quality status label')
    source_system: str | None = Field(default=None, description='source system')
    source_order_id: int | None = Field(default=None, description='source order id')
    source_order_no: str | None = Field(default=None, description='source order no')
    callback_ref: str | None = Field(default=None, description='callback ref')
    batch_no: str | None = Field(default=None, description='batch no')
    source_inventory_type: str | None = Field(default=None, description='source inventory type')
    source_inventory_id: int | None = Field(default=None, description='source inventory id')
    source_inventory_no: str | None = Field(default=None, description='source inventory no')
    source_operation_id: str | None = Field(default=None, description='source operation id')
    source_operation_name: str | None = Field(default=None, description='source operation name')
    target_operation_id: str | None = Field(default=None, description='target operation id')
    target_operation_name: str | None = Field(default=None, description='target operation name')
    location_id: int | None = Field(default=None, description='location id')
    location_no: str | None = Field(default=None, description='location no')
    location_name: str | None = Field(default=None, description='location name')
    remark: str | None = Field(default=None, description='remark')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_at: datetime | None = Field(default=None, description='updated at')
    created_by: int | None = Field(default=None, description='created by')
    updated_by: int | None = Field(default=None, description='updated by')


class PartInventoryQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inventory_no: str | None = Field(default=None, description='inventory no')
    inventory_type: str | None = Field(default=None, description='inventory type')
    warehouse_id: int | None = Field(default=None, description='warehouse id')
    warehouse_no: str | None = Field(default=None, description='warehouse no')
    warehouse_name: str | None = Field(default=None, description='warehouse name')
    project_no: str | None = Field(default=None, description='project no')
    mold_no: str | None = Field(default=None, description='mold no')
    mold_name: str | None = Field(default=None, description='mold name')
    part_no: str | None = Field(default=None, description='part no')
    part_name: str | None = Field(default=None, description='part name')
    completed_operation_text: str | None = Field(default=None, description='completed operation text')
    delivery_no: str | None = Field(default=None, description='delivery no')
    source_type: str | None = Field(default=None, description='source type')
    source_no: str | None = Field(default=None, description='source no')
    status: str | None = Field(default=None, description='legacy quality status')
    inventory_status: str | None = Field(default=None, description='inventory status')
    quality_status: str | None = Field(default=None, description='quality status')
    callback_ref: str | None = Field(default=None, description='callback ref')
    source_system: str | None = Field(default=None, description='source system')
    source_order_no: str | None = Field(default=None, description='source order no')
    begin_time: str | None = Field(default=None, description='begin time')
    end_time: str | None = Field(default=None, description='end time')


class PartInventoryPageQueryModel(PartInventoryQueryModel):
    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')


class DeletePartInventoryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='ids')


class OutsourceStartModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = None
    mold_no: str | None = None
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    quantity: float
    source_inventory_type: str | None = Field(
        default='virtual',
        validation_alias=AliasChoices('sourceInventoryType', 'source_inventory_type', 'currentInventoryType', 'current_inventory_type'),
    )
    source_inventory_id: int | None = Field(
        default=None,
        validation_alias=AliasChoices(
            'sourceInventoryId',
            'source_inventory_id',
            'currentInventoryId',
            'current_inventory_id',
            'inventoryId',
            'inventory_id',
        ),
    )
    source_inventory_no: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            'sourceInventoryNo',
            'source_inventory_no',
            'currentInventoryNo',
            'current_inventory_no',
            'inventoryNo',
            'inventory_no',
        ),
    )
    batch_no: str | None = None
    source_operation_id: str | None = None
    source_operation_name: str | None = None
    completed_operations: list[dict[str, Any]] | None = None
    pending_operations: list[dict[str, Any]] | None = None
    outsource_operations: list[dict[str, Any]] | None = None
    source_type: str | None = 'outsource_start'
    source_system: str | None = 'mold-scheduling'
    source_order_id: int | None = None
    source_order_no: str | None = None
    callback_ref: str
    warehouse_id: int | None = None
    outbound_source_type: str | None = None
    material_outbound_mode: str | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    material_quantity: float | None = None


class OutsourceOutboundTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    callback_ref: str
    outbound_source_type: str
    quantity: float
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    source_order_no: str | None = None
    source_system: str | None = 'mold-scheduling'
    current_inventory_type: str | None = None
    current_inventory_id: int | None = None
    completed_operations: list[dict[str, Any]] | None = None
    pending_operations: list[dict[str, Any]] | None = None
    outsource_operations: list[dict[str, Any]] | None = None
    material_outbound_mode: str | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    material_quantity: float | None = None
    warehouse_id: int | None = None


class OutsourceCompleteInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    mold_id: int | None = None
    mold_no: str | None = None
    part_id: int | None = None
    part_no: str | None = None
    part_name: str | None = None
    completed_quantity: float
    outsource_quantity: float | None = None
    return_seq: int | str | None = None
    qualified: bool = True
    completed_operations: list[dict[str, Any]] | None = None
    pending_operations: list[dict[str, Any]] | None = None
    target_inventory_type: str
    source_type: str | None = 'outsource_inbound'
    source_system: str | None = 'mold-scheduling'
    source_order_id: int | None = None
    source_order_no: str | None = None
    callback_ref: str
    warehouse_id: int | None = None


class ProductionFinishedInboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_system: str | None = 'mold-scheduling'
    biz_event_id: str
    event_time: datetime | None = None
    operator_name: str | None = None
    work_order_no: str
    mold_id: int | None = None
    mold_no: str | None = None
    part_id: int | None = None
    part_no: str
    part_name: str | None = None
    quantity: float
    completed_operations: list[dict[str, Any]] | None = None
    operation_ref: str | None = None
    source_order_id: int | None = None
    source_order_no: str | None = None
    callback_ref: str | None = None
    warehouse_id: int | None = None
    remark: str | None = None


class SemiFinishedStartProductionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inventory_id: int = Field(
        validation_alias=AliasChoices(
            'inventoryId',
            'inventory_id',
            'sourceInventoryId',
            'source_inventory_id',
            'currentInventoryId',
            'current_inventory_id',
        )
    )
    inventory_no: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            'inventoryNo',
            'inventory_no',
            'sourceInventoryNo',
            'source_inventory_no',
            'currentInventoryNo',
            'current_inventory_no',
        ),
    )
    quantity: float
    mold_id: int | None = None
    part_id: int | None = None
    source_inventory_type: str | None = 'semi_finished'
    target_inventory_type: str | None = 'virtual'
    source_operation_id: str | None = None
    target_operation_id: str
    target_operation_name: str | None = None
    callback_ref: str | None = None
    source_system: str | None = 'mold-scheduling'
    source_order_id: int | None = None
    source_order_no: str | None = None


class PartInventoryOutboundItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int | None = None
    outbound_id: int | None = None
    inventory_id: int
    inventory_no: str | None = None
    mold_no: str | None = None
    part_no: str | None = None
    part_name: str | None = None
    quantity: float
    callback_ref: str | None = None
    source_order_no: str | None = None
    operation_snapshot_json: list[dict[str, Any]] | dict[str, Any] | None = None


class PartInventoryOutboundModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    outbound_no: str | None = None
    outbound_type: str | None = 'outsource'
    status: str | None = 'draft'
    supplier_id: int | None = None
    supplier_name: str | None = None
    outbound_time: datetime | None = None
    callback_status: str | None = None
    callback_error: str | None = None
    remark: str | None = None
    created_by: int | None = None
    created_at: datetime | None = None
    confirmed_by: int | None = None
    confirmed_at: datetime | None = None
    items: list[PartInventoryOutboundItemModel] = Field(default_factory=list)


class PartInventoryOutboundPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    outbound_no: str | None = None
    outbound_type: str | None = None
    status: str | None = None
    supplier_name: str | None = None
    callback_status: str | None = None
    begin_time: str | None = None
    end_time: str | None = None
    page_num: int = Field(default=1, description='page number')
    page_size: int = Field(default=10, description='page size')
