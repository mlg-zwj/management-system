from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProcureBasePageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1, description='page num')
    page_size: int = Field(default=10, description='page size')


class ProcureSupplierQueryModel(ProcureBasePageQueryModel):
    keyword: str | None = Field(default=None, description='keyword')
    partner_code: str | None = Field(default=None, description='supplier code')
    partner_name: str | None = Field(default=None, description='supplier name')
    partner_type: int | None = Field(default=2, description='partner type, 0 means all')
    category_name: str | None = Field(default=None, description='category')
    region_name: str | None = Field(default=None, description='region')
    status: str | None = Field(default=None, description='status')


class ProcureSupplierModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    partner_code: str | None = Field(default=None, description='supplier code')
    partner_name: str | None = Field(default=None, description='supplier name')
    partner_type: int | None = Field(default=2, description='partner type')
    category_name: str | None = Field(default=None, description='category')
    region_name: str | None = Field(default=None, description='region')
    contact_name: str | None = Field(default=None, description='contact')
    contact_phone: str | None = Field(default=None, description='phone')
    priority: int | None = Field(default=100, description='priority')
    payment_terms: str | None = Field(default=None, description='payment terms')
    status: str | None = Field(default='active', description='status')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProcureSplitRuleQueryModel(ProcureBasePageQueryModel):
    keyword_text: str | None = Field(default=None, description='keyword')
    category_name: str | None = Field(default=None, description='category')
    status: str | None = Field(default=None, description='status')


class ProcureSplitRuleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    keyword_text: str | None = Field(default=None, description='keyword')
    category_name: str | None = Field(default=None, description='category')
    material_category: str | None = Field(default=None, description='material category')
    match_scope: str | None = Field(default='material_name', description='match scope')
    group_prefix: str | None = Field(default=None, description='group prefix')
    is_exact: int | None = Field(default=0, description='is exact')
    force_split: int | None = Field(default=0, description='force split')
    priority: int | None = Field(default=100, description='priority')
    status: str | None = Field(default='active', description='status')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')


class ProcurePriceQueryModel(ProcureBasePageQueryModel):
    material_no: str | None = Field(default=None, description='material no')
    material_name: str | None = Field(default=None, description='material name')
    material_mark: str | None = Field(default=None, description='steel mark')
    supplier_name: str | None = Field(default=None, description='supplier')
    effective_status: str | None = Field(default=None, description='effective status')
    approval_status: str | None = Field(default=None, description='approval status')
    source_type: str | None = Field(default=None, description='source type')
    source_ref: str | None = Field(default=None, description='source ref')


class ProcureSteelPriceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    material_mark: str | None = Field(default=None, description='steel mark')
    material_name: str | None = Field(default=None, description='material name')
    specification: str | None = Field(default=None, description='specification')
    unit_price: Decimal | None = Field(default=None, description='unit price')
    unit: str | None = Field(default='kg', description='unit')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_code: str | None = Field(default=None, description='supplier code')
    supplier_name: str | None = Field(default=None, description='supplier name')
    supplier_ids: list[int] = Field(default_factory=list, description='supplier ids')
    supplier_list: list['ProcureSteelPriceSupplierModel'] = Field(default_factory=list, description='supplier list')
    effective_status: str | None = Field(default='active', description='effective status')
    approval_status: str | None = Field(default='approved', description='approval status')
    effective_date: datetime | None = Field(default=None, description='effective date')
    expire_date: datetime | None = Field(default=None, description='expire date')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProcureSteelPriceSupplierModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    steel_price_id: int | None = Field(default=None, description='steel price id')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_code: str | None = Field(default=None, description='supplier code')
    supplier_name: str | None = Field(default=None, description='supplier name')
    is_primary: int | None = Field(default=0, description='primary supplier flag')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProcureSteelLongFeeRuleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_code: str | None = Field(default=None, description='supplier code')
    supplier_name: str | None = Field(default=None, description='supplier name')
    material_mark: str | None = Field(default=None, description='steel mark')
    length_start: Decimal | None = Field(default=None, description='length start')
    length_end: Decimal | None = Field(default=None, description='length end')
    fee_price: Decimal | None = Field(default=None, description='long fee price')
    unit: str | None = Field(default='piece', description='unit')
    effective_status: str | None = Field(default='active', description='effective status')
    approval_status: str | None = Field(default='approved', description='approval status')
    effective_date: datetime | None = Field(default=None, description='effective date')
    expire_date: datetime | None = Field(default=None, description='expire date')
    remark: str | None = Field(default=None, description='remark')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProcureHardwarePriceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='id')
    material_no: str | None = Field(default=None, description='material no')
    material_name: str | None = Field(default=None, description='material name')
    specification: str | None = Field(default=None, description='specification')
    brand: str | None = Field(default=None, description='brand')
    unit_price: Decimal | None = Field(default=None, description='unit price')
    unit: str | None = Field(default='pcs', description='unit')
    currency: str | None = Field(default='CNY', description='currency')
    tax_rate: Decimal | None = Field(default=Decimal('13.00'), description='tax rate')
    tax_included: int | None = Field(default=1, description='tax included')
    supplier_id: int | None = Field(default=None, description='supplier id')
    supplier_code: str | None = Field(default=None, description='supplier code')
    supplier_name: str | None = Field(default=None, description='supplier name')
    effective_status: str | None = Field(default='active', description='effective status')
    approval_status: str | None = Field(default='approved', description='approval status')
    effective_date: datetime | None = Field(default=None, description='effective date')
    expire_date: datetime | None = Field(default=None, description='expire date')
    remark: str | None = Field(default=None, description='remark')
    source_type: str | None = Field(default=None, description='source type')
    source_ref: str | None = Field(default=None, description='source ref')
    created_by: int | None = Field(default=None, description='created by')
    created_at: datetime | None = Field(default=None, description='created at')
    updated_by: int | None = Field(default=None, description='updated by')
    updated_at: datetime | None = Field(default=None, description='updated at')
    is_deleted: int | None = Field(default=0, description='is deleted')


class ProcureHardwarePriceListRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    brand: str | None = None
    unit_price: Decimal | None = None
    unit: str | None = None
    currency: str | None = None
    tax_rate: Decimal | None = None
    tax_included: int | None = None
    supplier_id: int | None = None
    supplier_code: str | None = None
    supplier_name: str | None = None
    effective_status: str | None = None
    approval_status: str | None = None
    effective_date: datetime | None = None
    expire_date: datetime | None = None
    source_type: str | None = None
    source_ref: str | None = None
    source_type_label: str | None = None
    exception_level: str = 'normal'
    exception_count: int = 0


class ProcureHardwarePriceClearGeneratedResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    deleted_count: int = 0


class ProcurePriceCompareRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_no: str | None = None
    material_name: str | None = None
    supplier_count: int = 0
    lowest_price: Decimal | None = None
    second_lowest_price: Decimal | None = None
    average_price: Decimal | None = None
    price_spread: Decimal | None = None
    recommended_supplier_id: int | None = None
    recommended_supplier_name: str | None = None
    risk_level: str = 'normal'
    quotes: list[dict] = Field(default_factory=list)


class ProcurePriceNegotiatedLineModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    price_id: int
    price_type: str | None = None
    source_type: str | None = None
    negotiated_price: Decimal
    remark: str | None = None


class ProcurePriceNegotiationSubmitModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    lines: list[ProcurePriceNegotiatedLineModel] = Field(default_factory=list)
    remark: str | None = None


class ProcurePriceNegotiationSubmitResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    approval_count: int = 0
    approval_ids: list[int] = Field(default_factory=list)


class ProcurePriceExceptionRowModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    exception_type: str
    exception_label: str
    material_no: str | None = None
    material_name: str | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    risk_level: str = 'warning'
    description: str | None = None


class ProcurePriceApprovalQueryModel(ProcureBasePageQueryModel):
    price_type: str | None = None
    action_type: str | None = None
    material_name: str | None = None
    supplier_name: str | None = None
    status: str | None = None


class ProcurePriceApprovalModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    price_type: str | None = None
    price_id: int | None = None
    action_type: str | None = None
    material_no: str | None = None
    material_name: str | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    before_price: Decimal | None = None
    after_price: Decimal | None = None
    status: str | None = 'pending'
    apply_reason: str | None = None
    approval_comment: str | None = None
    specification: str | None = None
    unit: str | None = None
    source_type: str | None = None
    source_ref: str | None = None
    applied_by: int | None = None
    applied_at: datetime | None = None
    approved_by: int | None = None
    approved_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    is_deleted: int | None = 0


class ProcurePriceApprovalActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    approval_comment: str | None = None


class DeleteIdsModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: str


ProcureSteelPriceModel.model_rebuild()
