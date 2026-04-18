from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel


class PurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    order_no: str | None = Field(default=None, description='订单号')
    request_id: int | None = Field(default=None, description='采购申请单ID')
    request_no: str | None = Field(default=None, description='申请单号')
    contract_id: int | None = Field(default=None, description='合同ID')
    contract_no: str | None = Field(default=None, description='合同编号')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    partner_id: int | None = Field(default=None, description='供应商ID')
    partner_name: str | None = Field(default=None, description='供应商名称')
    receive_mode: str | None = Field(default='company_warehouse', description='收货方式：company_warehouse-本公司仓库，direct_to_outsource-直送委外加工商')
    receive_party_type: str | None = Field(default='company', description='收货方类型：company-本公司，outsourcer-委外加工商')
    receive_party_id: int | None = Field(default=None, description='收货方ID')
    receive_party_name: str | None = Field(default=None, description='收货方名称')
    contact_person: str | None = Field(default=None, description='联系人')
    contact_phone: str | None = Field(default=None, description='联系电话')
    total_amount: float | None = Field(default=None, description='订单总金额')
    status: int | None = Field(default=None, description='状态：0-待确认，1-已确认，2-部分入库，3-已完成，4-已取消')
    supplier_confirm_status: int | None = Field(default=None, description='供应商接单状态：0待接单，1已接单，2已拒绝')
    supplier_confirm_time: datetime | None = Field(default=None, description='供应商接单时间')
    supplier_confirm_user_id: int | None = Field(default=None, description='供应商接单用户ID')
    supplier_confirm_user_name: str | None = Field(default=None, description='供应商接单用户名称')
    supplier_confirm_remark: str | None = Field(default=None, description='供应商接单备注')
    order_date: datetime | None = Field(default=None, description='下单日期')
    expected_date: datetime | None = Field(default=None, description='预计到货日期')
    payment_status: int | None = Field(default=None, description='付款状态')
    payment_amount: float | None = Field(default=None, description='已付款金额')
    buyer_id: int | None = Field(default=None, description='采购员ID')
    buyer_name: str | None = Field(default=None, description='采购员姓名')
    buyer_phone: str | None = Field(default=None, description='采购员联系方式')
    latest_expected_date: datetime | None = Field(default=None, description='供应商最新预计到货日期')
    delay_flag: int | None = Field(default=None, description='供应商是否延期')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    is_deleted: int | None = Field(default=None, description='软删除标记')
    created_by: int | None = Field(default=None, description='创建人')
    updated_by: int | None = Field(default=None, description='更新人')
    detail_list: list[PurchaseOrderDetailModel] | None = Field(default=None, description='采购订单明细列表')


class PurchaseOrderQueryModel(PurchaseOrderModel):
    begin_time: str | None = Field(default=None, description='开始时间')
    end_time: str | None = Field(default=None, description='结束时间')


class PurchaseOrderPageQueryModel(PurchaseOrderQueryModel):
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeletePurchaseOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的ID列表')


class PurchaseOrderSplitRequestModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_ids: list[int] = Field(default_factory=list, description='采购申请ID列表')
    request_detail_ids: list[int] = Field(default_factory=list, description='采购申请明细ID列表')
    split_mode: str | None = Field(default='auto_split', description='生成方式：auto_split-自动拆单，no_split-不拆单')
    expected_date: datetime | None = Field(default=None, description='订单预计到货日期')
    buyer_id: int | None = Field(default=None, description='采购员ID（为空时使用当前登录人）')
    buyer_name: str | None = Field(default=None, description='采购员姓名')
    remark: str | None = Field(default=None, description='订单备注（批量生成的订单共用）')


class PurchaseOrderSplitDetailPreviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    request_detail_id: int = Field(description='采购申请明细ID')
    request_id: int | None = Field(default=None, description='采购申请ID')
    request_no: str | None = Field(default=None, description='申请单号')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    mold_id: int | None = Field(default=None, description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    material_id: int | None = Field(default=None, description='物料ID')
    material_no: str | None = Field(default=None, description='物料编号')
    material_name: str | None = Field(default=None, description='物料名称')
    specification: str | None = Field(default=None, description='规格型号')
    unit: str | None = Field(default=None, description='单位')
    part_id: int | None = Field(default=None, description='零件ID')
    part_name: str | None = Field(default=None, description='零件名称')
    quantity: float = Field(default=0, description='申请数量')
    ordered_quantity: float = Field(default=0, description='已下单数量')
    remaining_quantity: float = Field(default=0, description='剩余可下单数量')
    unit_price: float | None = Field(default=None, description='预估单价')
    total_price: float = Field(default=0, description='当前可下单数量对应金额')


class PurchaseOrderSplitGroupPreviewModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int = Field(description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    mold_id: int = Field(description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    request_ids: list[int] = Field(default_factory=list, description='分组包含的申请ID')
    request_nos: list[str] = Field(default_factory=list, description='分组包含的申请单号')
    detail_count: int = Field(default=0, description='分组明细条数')
    total_quantity: float = Field(default=0, description='分组总数量')
    total_amount: float = Field(default=0, description='分组总金额')
    details: list[PurchaseOrderSplitDetailPreviewModel] = Field(default_factory=list, description='分组明细')


class PurchaseOrderSplitPreviewResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    group_count: int = Field(default=0, description='分组数量')
    total_detail_count: int = Field(default=0, description='可下单明细总条数')
    total_quantity: float = Field(default=0, description='可下单总数量')
    total_amount: float = Field(default=0, description='可下单总金额')
    groups: list[PurchaseOrderSplitGroupPreviewModel] = Field(default_factory=list, description='分组结果')


class PurchaseOrderBatchCreateItemModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_id: int = Field(description='新建采购订单ID')
    order_no: str = Field(description='新建采购订单号')
    supplier_id: int = Field(description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    mold_id: int = Field(description='模具ID')
    mold_no: str | None = Field(default=None, description='模具编号')
    request_ids: list[int] = Field(default_factory=list, description='订单关联申请ID')
    request_nos: list[str] = Field(default_factory=list, description='订单关联申请单号')
    detail_count: int = Field(default=0, description='明细条数')
    total_quantity: float = Field(default=0, description='总数量')
    total_amount: float = Field(default=0, description='总金额')


class PurchaseOrderBatchCreateResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    order_count: int = Field(default=0, description='生成订单数量')
    total_detail_count: int = Field(default=0, description='生成明细总条数')
    total_quantity: float = Field(default=0, description='生成总数量')
    total_amount: float = Field(default=0, description='生成总金额')
    orders: list[PurchaseOrderBatchCreateItemModel] = Field(default_factory=list, description='订单结果')
