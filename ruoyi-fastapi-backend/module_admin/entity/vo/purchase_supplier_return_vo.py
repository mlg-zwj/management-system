from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseSupplierReturnCreateDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_detail_id: int = Field(description='Source inbound detail ID')
    return_qty: float = Field(gt=0, description='Return quantity')
    reason: str | None = Field(default=None, description='Return reason')
    remark: str | None = Field(default=None, description='Remark')


class PurchaseSupplierReturnCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    remark: str | None = Field(default=None, description='Return remark')
    details: list[PurchaseSupplierReturnCreateDetailModel] = Field(default_factory=list, description='Return details')


class PurchaseSupplierReturnDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    return_id: int | None = None
    inbound_id: int | None = None
    inbound_detail_id: int | None = None
    material_batch_id: int | None = None
    batch_no: str | None = None
    supplier_delivery_id: int | None = None
    supplier_delivery_detail_id: int | None = None
    order_id: int | None = None
    order_no: str | None = None
    order_detail_id: int | None = None
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    unit: str | None = None
    inbound_qty: float = 0
    return_qty: float = 0
    reissued_qty: float = 0
    unit_price: float | None = None
    mold_no: str | None = None
    part_name: str | None = None
    warehouse: str | None = None
    reason: str | None = None
    remark: str | None = None
    created_at: datetime | None = None


class PurchaseSupplierReturnModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    return_no: str | None = None
    inbound_id: int | None = None
    inbound_no: str | None = None
    order_id: int | None = None
    order_no: str | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    status: str | None = None
    returned_at: datetime | None = None
    remark: str | None = None
    details: list[PurchaseSupplierReturnDetailModel] = Field(default_factory=list)


class PurchaseSupplierReturnSummaryLineModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_detail_id: int
    material_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    batch_no: str | None = None
    inbound_qty: float = 0
    batch_remaining_qty: float = 0
    returned_qty: float = 0
    returnable_qty: float = 0


class PurchaseSupplierReturnSummaryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    inbound_id: int
    inbound_no: str | None = None
    returnable_total_qty: float = 0
    returned_total_qty: float = 0
    lines: list[PurchaseSupplierReturnSummaryLineModel] = Field(default_factory=list)
    returns: list[PurchaseSupplierReturnModel] = Field(default_factory=list)


class PurchaseSupplierReturnCreateResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    return_id: int
    return_no: str
