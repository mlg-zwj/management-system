from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class TrialMoldModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = None
    trial_no: str | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    trial_type: str | None = None
    trial_machine: str | None = None
    trial_material: str | None = None
    trial_quantity: int | None = 0
    trial_date: datetime | None = None
    status: str | None = 'pending'
    trial_result: str | None = None
    trial_params: str | None = None
    defect_description: str | None = None
    improvement_suggestion: str | None = None
    trial_by: int | None = None
    trial_by_name: str | None = None
    confirm_by: int | None = None
    confirm_by_name: str | None = None
    confirm_time: datetime | None = None
    design_change_impact_flag: int | None = None
    design_change_impact_note: str | None = None
    remark: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TrialMoldQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    trial_no: str | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    trial_type: str | None = None
    status: str | None = None


class TrialMoldPageQueryModel(TrialMoldQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteTrialMoldModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str | None = None


class TrialMoldCompleteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    passed: bool = Field(description='是否试模通过')
    trial_result: str | None = Field(default=None, description='试模结果或问题描述')
    remark: str | None = Field(default=None, description='备注')


class DeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: int | None = None
    delivery_no: str | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    contract_id: int | None = None
    contract_no: str | None = None
    customer_id: int | None = None
    customer_name: str | None = None
    delivery_date: datetime | None = None
    delivery_type: str | None = None
    receiver_name: str | None = None
    receiver_phone: str | None = None
    receiver_address: str | None = None
    receive_time: datetime | None = None
    delivery_by: int | None = None
    delivery_by_name: str | None = None
    acceptance_result: int | None = None
    acceptance_remark: str | None = None
    status: str | None = 'pending'
    design_change_impact_flag: int | None = None
    design_change_impact_note: str | None = None
    remark: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DeliveryQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    delivery_no: str | None = None
    mold_id: int | None = None
    mold_no: str | None = None
    mold_name: str | None = None
    customer_name: str | None = None
    status: str | None = None
    acceptance_result: int | None = None


class DeliveryPageQueryModel(DeliveryQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteDeliveryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str | None = None
