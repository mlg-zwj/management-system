from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRejectTransferTaskPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1)
    page_size: int = Field(default=10)
    status: str | None = Field(default=None)
    source_order_no: str | None = Field(default=None)
    rejected_supplier_id: int | None = Field(default=None)


class PurchaseRejectTransferCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int
    supplier_name: str | None = None
    rank_no: int | None = None
    price: float | None = None
    match_reason: str | None = None


class PurchaseRejectTransferDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    source_order_detail_id: int
    request_detail_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    part_name: str | None = None
    transfer_quantity: float = 0


class PurchaseRejectTransferTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int
    source_group_id: int | None = None
    source_order_id: int
    source_order_no: str | None = None
    request_id: int | None = None
    request_no: str | None = None
    rejected_supplier_id: int | None = None
    rejected_supplier_name: str | None = None
    reject_reason: str | None = None
    status: str
    recommended_supplier_id: int | None = None
    recommended_supplier_name: str | None = None
    target_order_id: int | None = None
    target_order_no: str | None = None
    created_at: datetime | None = None
    details: list[PurchaseRejectTransferDetailModel] = Field(default_factory=list)
    candidates: list[PurchaseRejectTransferCandidateModel] = Field(default_factory=list)


class PurchaseRejectTransferConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int | None = None
    supplier_id: int
    delivery_date: datetime | None = None
    remark: str | None = None
