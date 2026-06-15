"""
委外加工模块 — Pydantic VO（View Object）请求/响应模型
"""
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================================
# 通用分页查询
# ============================================================================

class PageQuery(BaseModel):
    """通用分页查询参数"""
    page_num: int = Field(default=1, ge=1, description='页码')
    page_size: int = Field(default=10, ge=1, le=100, description='每页条数')


# ============================================================================
# 加工方/供应商
# ============================================================================

class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description='供应商名称')
    supplier_type: Optional[str] = Field(default='processor', description='类型：processor/material/other')
    category: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    address: Optional[str] = None
    legal_rep: Optional[str] = Field(default=None, description='法定代表人')
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    credit_code: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account: Optional[str] = None
    bank_account_name: Optional[str] = None
    rating: Optional[float] = None
    base_price: Optional[float] = None
    contract_amount: Optional[float] = None
    contract_start: Optional[date] = None
    contract_end: Optional[date] = None
    signed_at: Optional[date] = None
    remark: Optional[str] = None
    link_username: Optional[str] = None
    link_password: Optional[str] = None
    send_contract: bool = Field(default=False, description='创建成功后是否发送框架合同邮件')


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    supplier_type: Optional[str] = None
    category: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    address: Optional[str] = None
    legal_rep: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    credit_code: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account: Optional[str] = None
    bank_account_name: Optional[str] = None
    rating: Optional[float] = None
    base_price: Optional[float] = None
    contract_amount: Optional[float] = None
    contract_start: Optional[date] = None
    contract_end: Optional[date] = None
    signed_at: Optional[date] = None
    status: Optional[str] = None
    remark: Optional[str] = None
    link_username: Optional[str] = None
    link_password: Optional[str] = None


class SupplierQuery(PageQuery):
    name: Optional[str] = None
    supplier_type: Optional[str] = Field(default=None, description='processor/material/other')
    category: Optional[str] = None
    status: Optional[str] = None


class SupplierResponse(BaseModel):
    id: int
    name: str
    supplier_type: Optional[str] = None
    category: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    address: Optional[str] = None
    legal_rep: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    credit_code: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account: Optional[str] = None
    bank_account_name: Optional[str] = None
    rating: Optional[float] = None
    base_price: Optional[float] = None
    contract_amount: Optional[float] = None
    contract_start: Optional[date] = None
    contract_end: Optional[date] = None
    signed_at: Optional[date] = None
    status: Optional[str] = None
    remark: Optional[str] = None
    user_id: Optional[int] = None
    link_username: Optional[str] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


class SupplierQuery(PageQuery):
    name: Optional[str] = None
    supplier_type: Optional[str] = Field(default=None, description='processor/material/other')
    category: Optional[str] = None
    status: Optional[str] = None


class SupplierResponse(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    capability_names: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    address: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    credit_code: Optional[str] = None
    rating: Optional[float] = None
    base_price: Optional[float] = None
    status: Optional[str] = None
    remark: Optional[str] = None
    user_id: Optional[int] = None
    link_username: Optional[str] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 项目
# ============================================================================

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    customer: str = Field(..., min_length=1, max_length=255)
    deadline: Optional[date] = None
    unit_price: Optional[float] = None
    quantity: Optional[int] = None
    description: str = ''


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    customer: Optional[str] = None
    deadline: Optional[date] = None
    unit_price: Optional[float] = None
    quantity: Optional[int] = None
    description: Optional[str] = None
    status: Optional[str] = None


class ProjectQuery(PageQuery):
    name: Optional[str] = None
    customer: Optional[str] = None
    status: Optional[str] = None
    outsource_type: Optional[str] = None
    mold_no: Optional[str] = None
    project_no: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    project_no: str
    name: str
    customer: str
    deadline: Optional[date] = None
    unit_price: Optional[float] = None
    quantity: Optional[int] = None
    description: Optional[str] = None
    status: Optional[str] = None
    created_by: Optional[int] = None
    confirmed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    drawing_status: Optional[str] = None
    drawing_message: Optional[str] = None
    outsource_type: Optional[str] = None
    mold_nos: Optional[str] = None
    total_price: Optional[float] = None
    required_ship_date: Optional[date] = None
    required_receive_date: Optional[date] = None
    flow_status: Optional[str] = None
    flow_status_label: Optional[str] = None
    flow_phase: Optional[str] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 模具套
# ============================================================================

class MoldCreate(BaseModel):
    name: Optional[str] = None
    sort_no: Optional[int] = None
    remark: Optional[str] = None


class MoldResponse(BaseModel):
    id: int
    project_id: int
    name: Optional[str] = None
    sort_no: Optional[int] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 零件
# ============================================================================

class PartCreate(BaseModel):
    part_no: Optional[str] = None
    part_name: Optional[str] = None
    material: Optional[str] = None
    material_id: Optional[int] = None
    qty: int = Field(default=1, ge=1)
    spec: Optional[str] = None
    length_val: Optional[float] = None
    width_val: Optional[float] = None
    thickness_val: Optional[float] = None
    mold_id: Optional[int] = None
    part_type: Optional[str] = None
    processes: list[str] = Field(default_factory=list)
    process_method_ids: Optional[list[int]] = None


class PartUpdate(BaseModel):
    part_no: Optional[str] = None
    part_name: Optional[str] = None
    material: Optional[str] = None
    material_id: Optional[int] = None
    qty: Optional[int] = None
    spec: Optional[str] = None
    length_val: Optional[float] = None
    width_val: Optional[float] = None
    thickness_val: Optional[float] = None
    unit_price: Optional[float] = None
    processing_fee: Optional[float] = None
    heat_treatment_fee: Optional[float] = None
    total_amount: Optional[float] = None
    mold_id: Optional[int] = None
    part_type: Optional[str] = None
    processes: Optional[list[str]] = None
    process_method_ids: Optional[list[int]] = None


class PartResponse(BaseModel):
    id: int
    project_id: int
    mold_id: Optional[int] = None
    mold_no: Optional[str] = None
    part_no: Optional[str] = None
    part_name: Optional[str] = None
    material: Optional[str] = None
    qty: Optional[int] = None
    spec: Optional[str] = None
    length_val: Optional[float] = None
    width_val: Optional[float] = None
    thickness_val: Optional[float] = None
    cost_matched: Optional[bool] = None
    unit_price: Optional[float] = None
    processing_fee: Optional[float] = None
    heat_treatment_fee: Optional[float] = None
    total_amount: Optional[float] = None
    required_ship_date: Optional[date] = None
    required_receive_date: Optional[date] = None
    accounting_process: Optional[str] = None
    accounting_process_display: Optional[str] = None
    part_type: Optional[str] = None
    processes_json: Optional[Any] = None
    process_method_ids: Optional[Any] = None
    status: Optional[str] = None
    heat_treatment: Optional[str] = None
    accounting_process: Optional[str] = None
    weight_kg: Optional[float] = None
    length_val: Optional[float] = None
    width_val: Optional[float] = None
    height_val: Optional[float] = None
    drawing_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 询价
# ============================================================================

class InquiryCreate(BaseModel):
    project_id: int
    title: str = Field(..., min_length=1, max_length=255)
    scope_json: Optional[list[dict]] = None
    deadline: Optional[date] = None
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    customer_phone: Optional[str] = None
    order_no: Optional[str] = None
    inquiry_date: Optional[date] = None
    delivery_date: Optional[date] = None
    material_preparation: Optional[str] = Field(default='our_side', description='备料情况：our_side-我方备料 supplier-加工方备料')


class InquirySend(BaseModel):
    supplier_ids: list[int] = Field(..., min_length=1)


class AssignOrderBySupplier(BaseModel):
    """按加工方直接发工单（无需加工方在线报价）"""
    supplier_id: int = Field(..., description='加工方ID')
    unit_price: Optional[float] = Field(default=None, description='工单金额，可传参考价')


class InquiryQuery(PageQuery):
    project_id: Optional[int] = None
    status: Optional[str] = None


class InquiryResponse(BaseModel):
    id: int
    project_id: int
    title: str
    scope_json: Optional[Any] = None
    deadline: Optional[date] = None
    status: Optional[str] = None
    closed_at: Optional[datetime] = None
    winning_quote_id: Optional[int] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    customer_phone: Optional[str] = None
    order_no: Optional[str] = None
    inquiry_date: Optional[date] = None
    delivery_date: Optional[date] = None
    material_preparation: Optional[str] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 报价
# ============================================================================

class QuoteSubmit(BaseModel):
    unit_price: Optional[float] = None
    lead_time_days: Optional[int] = None
    delivery_date: Optional[str] = None
    note: Optional[str] = None
    lines: Optional[list[dict]] = None


class QuoteDraftSave(BaseModel):
    draft_quote_json: Optional[list[dict]] = None


class QuoteDecline(BaseModel):
    decline_remark: str = Field(..., min_length=1, description='拒绝备注')


class QuoteResponse(BaseModel):
    id: int
    invitation_id: int
    unit_price: Optional[float] = None
    lead_time_days: Optional[int] = None
    delivery_date: Optional[date] = None
    note: Optional[str] = None
    lines_json: Optional[Any] = None
    submitted_by: Optional[int] = None
    submitted_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 委外工单
# ============================================================================

class OutsourceOrderResponse(BaseModel):
    id: int
    request_id: Optional[int] = None
    quotation_id: Optional[int] = None
    supplier_id: int
    project_id: Optional[int] = None
    part_id: Optional[int] = None
    order_no: str
    process_name: Optional[str] = None
    unit_price: Optional[float] = None
    quantity: Optional[int] = None
    total_amount: Optional[float] = None
    lead_time_days: Optional[int] = None
    plan_delivery_date: Optional[datetime] = None
    actual_delivery_date: Optional[datetime] = None
    status: Optional[str] = None
    stage: Optional[str] = None
    quality_status: Optional[str] = None
    remark: Optional[str] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


class OrderStatusTransition(BaseModel):
    to_status: str = Field(..., pattern=r'^(accepted|producing|delivered|cancelled)$')
    note: Optional[str] = None


# ============================================================================
# 附件
# ============================================================================

class AttachmentResponse(BaseModel):
    id: int
    related_type: str
    related_id: int
    file_name: str
    file_path: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    category: Optional[str] = None
    uploaded_by: Optional[int] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 批量询价
# ============================================================================

class BatchInquiryRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    deadline: Optional[date] = None
    supplier_ids: list[int] = Field(..., min_length=1)


# ============================================================================
# 按项目分组的询价汇总
# ============================================================================

class QuoteHistoryBrief(BaseModel):
    """供应商报价历史条目"""
    quotation_id: Optional[int] = None
    invitation_id: Optional[int] = None
    request_id: Optional[int] = None
    unit_price: Optional[float] = None
    lead_time_days: Optional[int] = None
    delivery_date: Optional[date] = None
    lines_json: Optional[Any] = None
    note: Optional[str] = None
    quoted_at: Optional[datetime] = None
    is_current: bool = False


class GroupedSupplierQuote(BaseModel):
    """分组后每个加工方的报价信息"""
    supplier_id: int
    supplier_name: str
    province: Optional[str] = None
    city: Optional[str] = None
    invitation_id: Optional[int] = None
    invitation_status: Optional[str] = None  # sent/draft_quoted/quoted/declined
    request_id: Optional[int] = None  # 关联的询价单ID
    quotation_id: Optional[int] = None
    unit_price: Optional[float] = None
    lead_time_days: Optional[int] = None
    delivery_date: Optional[date] = None  # 询价单中用户指定的交付日期
    quote_delivery_date: Optional[date] = None  # 加工商报价时承诺的交付日期
    lines_json: Optional[Any] = None
    note: Optional[str] = None
    quoted_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    rank: Optional[int] = None
    rank_description: Optional[str] = None
    has_effective_order: bool = False
    award_blocked_reason: Optional[str] = None
    quote_history: list[QuoteHistoryBrief] = Field(default_factory=list)


class GroupedInquiryBrief(BaseModel):
    """分组中每个询价单的摘要（用于导出）"""
    id: int
    title: Optional[str] = None
    scope_json: Optional[Any] = None
    deadline: Optional[date] = None
    status: Optional[str] = None
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    customer_phone: Optional[str] = None
    order_no: Optional[str] = None
    inquiry_date: Optional[date] = None
    delivery_date: Optional[date] = None
    material_preparation: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


class DrawingBrief(BaseModel):
    """图纸简要信息（用于询价/报价页面展示下载链接）"""
    id: int
    mold_code: str
    part_code: str
    file_name: str
    file_size_kb: Optional[int] = None
    download_url: str
    file_3d: Optional[str] = None


class InquiryGroupedResponse(BaseModel):
    """按项目分组的询价汇总"""
    project_id: int
    project_name: Optional[str] = None
    project_no: Optional[str] = None
    inquiry_count: int = 0
    latest_inquiry_at: Optional[datetime] = None
    quoted_supplier_count: int = 0
    total_supplier_count: int = 0
    suppliers: list[GroupedSupplierQuote] = Field(default_factory=list)
    inquiries: list[GroupedInquiryBrief] = Field(default_factory=list)
    has_order: bool = False
    project_drawings: list[DrawingBrief] = Field(default_factory=list)
    outsource_type: Optional[str] = None
    mold_nos: Optional[str] = None


# ============================================================================
# 聊天
# ============================================================================

class ChatMessageVO(BaseModel):
    id: int
    session_id: int
    sender_type: str
    sender_name: Optional[str] = None
    content: str
    message_type: str = 'text'
    extra_data: Optional[dict] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True, 'populate_by_name': True, 'alias_generator': lambda x: ''.join(
        word.capitalize() if i else word for i, word in enumerate(x.split('_'))
    )}


class ChatSessionVO(BaseModel):
    id: int
    our_user_id: int
    our_user_name: Optional[str] = None
    supplier_id: int
    supplier_user_id: Optional[int] = None
    supplier_name: Optional[str] = None
    project_id: Optional[int] = None
    request_id: Optional[int] = None
    status: str = 'inquiring'
    last_message: Optional[str] = None
    last_message_type: Optional[str] = None
    last_message_at: Optional[datetime] = None
    is_pinned: bool = False
    unread: int = 0
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True, 'populate_by_name': True, 'alias_generator': lambda x: ''.join(
        word.capitalize() if i else word for i, word in enumerate(x.split('_'))
    )}


# ============================================================================
# 合同发送
# ============================================================================

class SendContractRequest(BaseModel):
    supplier_id: int = Field(..., description='加工方ID')
    recipient_email: Optional[str] = Field(default=None, description='收件邮箱（留空则从供应商档案自动获取）')
    extra_values: Optional[dict[str, str]] = Field(default=None, description='额外占位符覆盖值')


class BatchSendContractRequest(BaseModel):
    email_map: Optional[dict[str, str]] = Field(
        default=None, description='邮箱覆盖映射 {"supplier_id": "email"}，留空则全部从供应商档案获取'
    )
    extra_values: Optional[dict[str, str]] = Field(default=None, description='额外占位符覆盖值')


class ContractRecordResponse(BaseModel):
    id: int
    inquiry_id: int
    supplier_id: int
    supplier_name: Optional[str] = None
    recipient_email: str
    status: str
    smtp_message_id: Optional[str] = None
    error_message: Optional[str] = None
    sent_at: Optional[datetime] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True}


# ============================================================================
# 图纸相关
# ============================================================================

class DrawingResponse(BaseModel):
    """图纸响应"""
    id: int
    mold_code: str
    part_code: str
    file_name: str
    file_path: str
    file_size_kb: Optional[int] = None
    version: int = 1
    is_latest: bool = True
    source_type: Optional[str] = 'auto_split'
    split_at: Optional[datetime] = None
    status: Optional[str] = 'available'
    remark: Optional[str] = None
    download_url: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {'from_attributes': True, 'populate_by_name': True, 'alias_generator': lambda x: ''.join(
        word.capitalize() if i else word for i, word in enumerate(x.split('_'))
    )}


class DrawingLookupRequest(BaseModel):
    """批量查找图纸请求"""
    mold_code: str = Field(..., description='模具编号')
    part_codes: str = Field(..., description='零件编号列表，逗号分隔')


class DrawingLookupItem(BaseModel):
    """单个零件的图纸查找结果"""
    part_code: str
    found: bool = False
    source: Optional[str] = None
    download_url: Optional[str] = None
    file_path: Optional[str] = None
    message: Optional[str] = None


class DrawingSplitRequest(BaseModel):
    """手动拆图请求"""
    mold_code: str = Field(..., description='模具编号')
    part_codes: str = Field(..., description='要拆的零件编号，逗号分隔')


class DrawingPreviewResponse(BaseModel):
    """原图预览响应"""
    success: bool = False
    mold_code: Optional[str] = None
    source_dwg: Optional[str] = None
    sub_drawings: Optional[list] = None
    total: Optional[int] = None
    message: Optional[str] = None


# ============================================================================
# 排产直推 — 接收/查询/决策
# ============================================================================

class SchedulingLineItem(BaseModel):
    """排产推送明细行 — 字段与 mold-scheduling 推送的 camelCase 键完全对齐"""
    callback_ref: str = Field(..., alias='callbackRef', description='排产侧主关联键')
    source_system: Optional[str] = Field(default=None, alias='sourceSystem')
    source_order_no: Optional[str] = Field(default=None, alias='sourceOrderNo')
    mold_id: Optional[str] = Field(default=None, alias='moldId')
    mold_no: str = Field(..., alias='moldNo')
    part_id: Optional[str] = Field(default=None, alias='partId')
    part_no: str = Field(..., alias='partNo')
    part_name: Optional[str] = Field(default=None, alias='partName')
    material: Optional[str] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    qty: float = Field(default=1, alias='quantity')
    weight_kg: Optional[float] = Field(default=None, alias='weightKg')
    heat_treatment: Optional[str] = Field(default=None, alias='heatTreatment')
    accounting_process: Optional[str] = Field(default=None, alias='accountingProcess')
    outsource_scope: Optional[str] = Field(default=None, alias='outsourceScope')
    is_first_operation: Optional[bool] = Field(default=None, alias='isFirstOperationOutsource')
    is_end_operation: Optional[bool] = Field(default=None, alias='isEndOperationOutsource')
    outbound_source_type: Optional[str] = Field(default=None, alias='outboundSourceType')
    completed_operations: Optional[list] = Field(default=None, alias='completedOperations')
    pending_operations: Optional[list] = Field(default=None, alias='pendingOperations')
    outsource_operations: Optional[list] = Field(default=None, alias='outsourceOperations')
    required_ship_date: Optional[str] = Field(default=None, alias='requiredShipDate')
    required_receive_date: Optional[str] = Field(default=None, alias='requiredReceiveDate')
    unit_price: Optional[float] = Field(default=None, alias='unitPrice')
    processing_fee: Optional[float] = Field(default=None, alias='processingFee')
    heat_treatment_fee: Optional[float] = Field(default=None, alias='heatTreatmentFee')
    total_amount: Optional[float] = Field(default=None, alias='totalAmount')
    # 物料出库相关（第一道工序委外时 outboundSourceType=material）
    material_outbound_mode: Optional[str] = Field(default=None, alias='materialOutboundMode')
    material_id: Optional[str] = Field(default=None, alias='materialId')
    material_no: Optional[str] = Field(default=None, alias='materialNo')
    material_name: Optional[str] = Field(default=None, alias='materialName')
    material_quantity: Optional[float] = Field(default=None, alias='materialQuantity')
    # 库存来源信息
    current_inventory_type: Optional[str] = Field(default=None, alias='currentInventoryType')
    current_inventory_id: Optional[str] = Field(default=None, alias='currentInventoryId')
    current_inventory_no: Optional[str] = Field(default=None, alias='currentInventoryNo')
    source_inventory_type: Optional[str] = Field(default=None, alias='sourceInventoryType')
    source_inventory_id: Optional[str] = Field(default=None, alias='sourceInventoryId')
    source_inventory_no: Optional[str] = Field(default=None, alias='sourceInventoryNo')
    remark: Optional[str] = None

    model_config = {'populate_by_name': True, 'extra': 'allow'}


class SchedulingImportRequest(BaseModel):
    """排产推送导入请求"""
    batch_no: str = Field(..., alias='batchNo')
    outsource_type: str = Field(default='part', alias='outsourceType')
    source_system: str = Field(default='mold-scheduling', alias='sourceSystem')
    remark: Optional[str] = None
    lines: list[SchedulingLineItem]

    model_config = {'populate_by_name': True}


class SchedulingImportResponse(BaseModel):
    """排产推送导入响应"""
    batch_id: int
    batch_no: str
    total_lines: int
    created_lines: int
    skipped_lines: int


class SchedulingBatchQuery(PageQuery):
    """排产批次查询"""
    status: Optional[str] = None
    batch_no: Optional[str] = None


class SchedulingDecideRequest(BaseModel):
    """决策创建项目请求"""
    title: Optional[str] = Field(default=None, description='项目标题（默认按批次号生成）')


class SchedulingDecideResponse(BaseModel):
    """决策创建项目响应"""
    project_id: int
    project_no: str
    upload_batch_id: int
    total_lines: int
