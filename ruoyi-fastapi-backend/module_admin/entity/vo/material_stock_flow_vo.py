from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MaterialStockFlowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    flow_no: str | None = None
    flow_type: str | None = None
    business_type: str | None = None
    outbound_flag: str | None = None
    source_type: str | None = None
    source_id: int | None = None
    source_no: str | None = None
    source_line_id: int | None = None
    related_flow_id: int | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    unit: str | None = None
    quantity: float | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    outsource_id: int | None = None
    outsource_name: str | None = None
    order_id: int | None = None
    order_no: str | None = None
    mold_no: str | None = None
    part_no: str | None = None
    part_name: str | None = None
    operator_id: int | None = None
    operator_name: str | None = None
    flow_time: datetime | None = None
    remark: str | None = None
    created_at: datetime | None = None

    flow_type_label: str | None = None
    business_type_label: str | None = None
    outbound_flag_label: str | None = None


class MaterialStockFlowPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1)
    page_size: int = Field(default=10)
    flow_type: str | None = None
    business_type: str | None = None
    outbound_flag: str | None = None
    material_keyword: str | None = None
    source_no: str | None = None
    order_no: str | None = None
    mold_no: str | None = None
    begin_time: str | None = None
    end_time: str | None = None
