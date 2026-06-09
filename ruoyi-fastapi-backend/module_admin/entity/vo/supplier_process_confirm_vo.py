from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class SupplierProcessConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='Primary key')
    confirm_no: str | None = Field(default=None, description='Confirm no')
    source_type: str | None = Field(default=None, description='Source type')
    source_id: int | None = Field(default=None, description='Source id')
    source_no: str | None = Field(default=None, description='Source no')
    operation_type: str | None = Field(default=None, description='Operation type')
    supplier_id: int | None = Field(default=None, description='Supplier id')
    supplier_name: str | None = Field(default=None, description='Supplier name')
    confirm_status: str | None = Field(default=None, description='Confirm status')
    processed_result: str | None = Field(default=None, description='Processed result')
    request_reason: str | None = Field(default=None, description='Request reason')
    supplier_remark: str | None = Field(default=None, description='Supplier remark')
    request_by: int | None = Field(default=None, description='Request by')
    request_by_name: str | None = Field(default=None, description='Request by name')
    request_time: datetime | None = Field(default=None, description='Request time')
    confirm_by: int | None = Field(default=None, description='Confirm by')
    confirm_by_name: str | None = Field(default=None, description='Confirm by name')
    confirm_time: datetime | None = Field(default=None, description='Confirm time')
    create_time: datetime | None = Field(default=None, description='Create time')
    update_time: datetime | None = Field(default=None, description='Update time')
    is_deleted: int | None = Field(default=None, description='Is deleted')


class SupplierProcessConfirmPageQueryModel(SupplierProcessConfirmModel):
    page_num: int = Field(default=1, description='Page number')
    page_size: int = Field(default=10, description='Page size')
    begin_time: str | None = Field(default=None, description='Begin time')
    end_time: str | None = Field(default=None, description='End time')


class SupplierProcessConfirmCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_type: str = Field(description='Source type: purchase_order/outsourcing_order')
    source_id: int = Field(description='Source id')
    operation_type: str = Field(description='Operation type: cancel/return/change_supplier')
    request_reason: str | None = Field(default=None, description='Request reason')


class SupplierProcessConfirmSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    confirm_id: int = Field(description='Confirm id')
    processed_result: str = Field(description='Processed result: processed/not_processed')
    supplier_remark: str | None = Field(default=None, description='Supplier remark')


class SupplierProcessCancelExecuteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_type: str = Field(description='Source type: purchase_order/outsourcing_order')
    source_id: int = Field(description='Source id')
    confirm_id: int | None = Field(default=None, description='Confirm id')
    receive_warehouse_id: int | None = Field(default=None, description='Reserved company warehouse id')
    change_direct_delivery: bool | None = Field(default=False, description='Reserved direct delivery change flag')
