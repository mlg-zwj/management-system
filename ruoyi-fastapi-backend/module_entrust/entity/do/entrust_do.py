"""
委外加工模块 — SQLAlchemy ORM 模型
表名前缀 entrust_*，避免与同事的 mold/project 等表冲突
"""
from datetime import datetime

from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, Integer,
    Numeric, String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class EntrustSupplier(Base):
    """加工方/供应商表"""
    __tablename__ = 'entrust_suppliers'
    __table_args__ = (
        UniqueConstraint('name', name='uk_entrust_supplier_name'),
        {'comment': '加工方/供应商表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    name = Column(String(255), nullable=False, comment='供应商名称')
    supplier_type = Column(String(32), default='processor', comment='类型：processor-加工方 material-材料方 other-其他')
    category = Column(String(128), comment='供应商分类')
    province = Column(String(64), comment='省')
    city = Column(String(64), comment='市')
    district = Column(String(64), comment='区/县')
    address = Column(String(512), comment='详细地址')
    legal_rep = Column(String(64), comment='法定代表人')
    contact_name = Column(String(64), comment='联系人')
    contact_phone = Column(String(32), comment='联系电话')
    contact_email = Column(String(255), comment='联系邮箱（合同发送收件地址）')
    credit_code = Column(String(64), comment='统一社会信用代码')
    bank_name = Column(String(128), comment='开户银行')
    bank_account = Column(String(64), comment='银行账号')
    bank_account_name = Column(String(128), comment='银行开户名')
    rating = Column(Numeric(4, 2), comment='评分')
    status = Column(String(32), default='active', comment='状态：active-启用 disabled-停用')
    base_price = Column(Numeric(14, 2), comment='基准加工单价（参考价）')
    contract_amount = Column(Numeric(14, 2), comment='框架合同额度')
    contract_start = Column(Date, comment='合同起始日期')
    contract_end = Column(Date, comment='合同终止日期')
    signed_at = Column(Date, comment='合同签订日期')
    remark = Column(Text, comment='备注')
    user_id = Column(BigInteger, comment='关联系统用户ID（加工方登录账号）')
    created_by = Column(BigInteger, comment='创建人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustProject(Base):
    """委外项目表"""
    __tablename__ = 'entrust_projects'
    __table_args__ = (
        UniqueConstraint('project_no', name='uk_entrust_project_no'),
        {'comment': '委外项目表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    project_no = Column(String(64), nullable=False, comment='项目编号')
    name = Column(String(255), nullable=False, comment='项目名称')
    customer = Column(String(255), nullable=False, comment='客户名称')
    deadline = Column(Date, comment='交期')
    unit_price = Column(Numeric(14, 2), comment='单价')
    quantity = Column(Integer, comment='数量')
    description = Column(Text, comment='项目描述')
    status = Column(String(32), nullable=False, default='pending_decision', comment='状态：pending_decision/confirmed/in_progress/completed')
    created_by = Column(BigInteger, comment='创建人')
    confirmed_at = Column(DateTime, comment='确认时间')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    drawing_status = Column(String(32), default='none', comment='拆图状态：none/splitting/done/partial/error')
    drawing_message = Column(Text, default=None, comment='拆图结果信息')
    outsource_type = Column(String(32), default='part', comment='委外类型：part/operation')


class EntrustMold(Base):
    """模具套表"""
    __tablename__ = 'entrust_molds'
    __table_args__ = {'comment': '模具套表'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    project_id = Column(Integer, nullable=False, comment='项目ID')
    name = Column(String(255), comment='模具套名称')
    sort_no = Column(Integer, default=0, comment='排序号')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustPart(Base):
    """零件表"""
    __tablename__ = 'entrust_parts'
    __table_args__ = {'comment': '零件表'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    project_id = Column(Integer, nullable=False, comment='项目ID')
    mold_id = Column(Integer, comment='模具套ID')
    part_no = Column(String(64), nullable=False, comment='零件编号')
    part_name = Column(String(255), comment='零件名称')
    material = Column(String(64), comment='材料')
    material_id = Column(Integer, comment='材料ID(外键)')
    qty = Column(Integer, nullable=False, default=1, comment='数量')
    spec = Column(String(255), comment='规格（L×W×T 合并展示，可由三字段生成）')
    length_val = Column(Numeric(14, 2), comment='长度 L (mm)')
    width_val = Column(Numeric(14, 2), comment='宽度 W (mm)')
    thickness_val = Column(Numeric(14, 2), comment='厚度 T (mm)')
    cost_matched = Column(Integer, default=0, comment='91成本库是否匹配到价：0否 1是')
    unit_price = Column(Numeric(14, 2), comment='核算单价(元)')
    processing_fee = Column(Numeric(14, 2), comment='核算加工费(元)')
    heat_treatment_fee = Column(Numeric(14, 2), comment='核算热处理费(元)')
    total_amount = Column(Numeric(14, 2), comment='核算合计(元)')
    required_ship_date = Column(Date, comment='需求发货日期')
    required_receive_date = Column(Date, comment='需求收货日期')
    accounting_process = Column(String(200), comment='核算加工工艺')
    part_type = Column(String(32), comment='零件类型：die/ins/part/frame/std')
    processes_json = Column(JSONB, comment='工序列表JSON')
    process_method_ids = Column(JSONB, comment='工艺方法ID列表')
    heat_treatment = Column(String(255), comment='热处理')
    accounting_process = Column(String(255), comment='核算工序')
    weight_kg = Column(Numeric(10, 3), comment='重量(kg)')
    length_val = Column(Numeric(10, 2), comment='长(mm)')
    width_val = Column(Numeric(10, 2), comment='宽(mm)')
    height_val = Column(Numeric(10, 2), comment='高(mm)')
    status = Column(String(32), default='pending', comment='状态')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustProcessMethod(Base):
    """工艺方法基础表"""
    __tablename__ = 'entrust_process_methods'
    __table_args__ = (
        UniqueConstraint('name', name='uk_entrust_process_method_name'),
        {'comment': '工艺方法基础表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    name = Column(String(64), nullable=False, comment='工艺名称（如CNC开粗、热处理）')
    category = Column(String(64), comment='分类')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustProcessCode(Base):
    """工艺代码对照表（带父子层级）"""
    __tablename__ = 'entrust_process_codes'
    __table_args__ = (
        UniqueConstraint('code', name='uk_entrust_process_code'),
        {'comment': '工艺代码对照表（父子层级）'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    code = Column(String(32), nullable=False, unique=True, comment='工序代码：Z-钻床 X-铣床 WC-快丝等')
    name = Column(String(64), nullable=False, comment='工序名称：钻床、铣床、快丝等')
    parent_id = Column(Integer, comment='父级ID（NULL表示顶级分类）')
    sort_no = Column(Integer, default=0, comment='排序号')
    tolerance = Column(String(255), comment='余量精度/加工要求')
    equipment = Column(String(64), comment='所需设备类型')
    price_note = Column(Text, comment='单价说明')
    is_active = Column(Integer, default=1, comment='是否启用：0-禁用 1-启用')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustProcessRoute(Base):
    """常用工艺路线（工序代码用 - 连接）"""
    __tablename__ = 'entrust_process_routes'
    __table_args__ = (
        UniqueConstraint('route_code', name='uk_entrust_process_route'),
        {'comment': '常用工艺路线'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    route_code = Column(String(512), nullable=False, comment='路线编码，如 M-WC-QC')
    sort_no = Column(Integer, default=0, comment='排序号')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustMaterial(Base):
    """材料基础表"""
    __tablename__ = 'entrust_materials'
    __table_args__ = {'comment': '材料基础表'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    name = Column(String(128), nullable=False, comment='材料名称')
    spec = Column(String(128), comment='规格')
    category = Column(String(64), comment='分类')
    unit = Column(String(32), comment='单位')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustSupplierCapability(Base):
    """加工方能力表"""
    __tablename__ = 'entrust_supplier_capabilities'
    __table_args__ = (
        UniqueConstraint('supplier_id', 'process_code_id', name='uk_entrust_sup_cap_code'),
        {'comment': '加工方能力表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    process_name = Column(String(64), comment='工艺名称（兼容旧数据）')
    process_code_id = Column(Integer, comment='工艺代码ID（关联 entrust_process_codes.id）')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustCategoryProcessMapping(Base):
    """分类→工序代码映射表"""
    __tablename__ = 'entrust_category_process_mapping'
    __table_args__ = (
        UniqueConstraint('category_name', name='uk_category_process_mapping_name'),
        {'comment': '分类→工序代码映射表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    category_name = Column(String(128), nullable=False, comment='分类名称（标准或别名）')
    process_code_ids = Column(JSONB, nullable=False, default=list, comment='对应的工序代码ID列表')
    is_active = Column(Integer, default=1, comment='是否启用：0-禁用 1-启用')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustOutsourceRequest(Base):
    """委外询价单"""
    __tablename__ = 'entrust_outsource_requests'
    __table_args__ = {'comment': '委外询价单'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    project_id = Column(Integer, nullable=False, comment='项目ID')
    title = Column(String(255), nullable=False, comment='询价标题')
    scope_json = Column(JSONB, comment='询价范围(零件-工序维度)')
    deadline = Column(Date, comment='报价截止日期')
    status = Column(String(32), nullable=False, default='draft', comment='状态：draft/sent/closed/awarded')
    closed_at = Column(DateTime, comment='截止时间')
    winning_quote_id = Column(Integer, comment='中标报价ID')
    created_by = Column(BigInteger, comment='创建人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    # 询价单扩展字段
    customer_name = Column(String(255), comment='客户名称（我方）')
    customer_contact = Column(String(64), comment='客户联系人')
    customer_phone = Column(String(32), comment='客户电话')
    order_no = Column(String(64), comment='订单号')
    inquiry_date = Column(Date, comment='询价日期')
    delivery_date = Column(Date, comment='交付日期')
    material_preparation = Column(String(32), default='our_side', comment='备料情况：our_side-我方备料 supplier-加工方备料')
    merged_drawing_path = Column(String(512), comment='合并图纸文件路径')


class EntrustInvitation(Base):
    """询价邀请"""
    __tablename__ = 'entrust_invitations'
    __table_args__ = (
        UniqueConstraint('request_id', 'supplier_id', name='uk_entrust_inv_req_sup'),
        {'comment': '询价邀请'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    request_id = Column(Integer, nullable=False, comment='询价单ID')
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    status = Column(String(32), nullable=False, default='sent', comment='状态：sent/draft_quoted/quoted/declined')
    sent_at = Column(DateTime, nullable=False, default=datetime.now, comment='发送时间')
    quoted_at = Column(DateTime, comment='报价时间')
    decline_remark = Column(Text, comment='拒绝备注')
    draft_quote_json = Column(JSONB, comment='报价草稿(未发送前可反复修改)')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustQuotation(Base):
    """报价单"""
    __tablename__ = 'entrust_quotations'
    __table_args__ = {'comment': '报价单'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    invitation_id = Column(Integer, nullable=False, unique=True, comment='邀请ID')
    unit_price = Column(Numeric(14, 2), comment='单价')
    lead_time_days = Column(Integer, comment='交期(天)')
    delivery_date = Column(Date, comment='加工方承诺交付日期')
    note = Column(Text, comment='备注')
    lines_json = Column(JSONB, comment='逐项报价明细')
    submitted_by = Column(BigInteger, comment='报价人')
    submitted_at = Column(DateTime, nullable=False, default=datetime.now, comment='报价时间')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustQuotationHistory(Base):
    """报价历史（同一邀请再次报价时归档上一版）"""
    __tablename__ = 'entrust_quotation_history'
    __table_args__ = {'comment': '委外报价历史'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    invitation_id = Column(Integer, nullable=False, comment='邀请ID')
    project_id = Column(Integer, comment='项目ID')
    supplier_id = Column(Integer, comment='加工方ID')
    source_quotation_id = Column(Integer, comment='被归档的报价单ID')
    unit_price = Column(Numeric(14, 2), comment='单价')
    lead_time_days = Column(Integer, comment='交期(天)')
    delivery_date = Column(Date, comment='加工方承诺交付日期')
    note = Column(Text, comment='备注')
    lines_json = Column(JSONB, comment='逐项报价明细')
    submitted_by = Column(BigInteger, comment='报价人')
    submitted_at = Column(DateTime, comment='原报价时间')
    archived_at = Column(DateTime, nullable=False, default=datetime.now, comment='归档时间')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustOutsourceOrder(Base):
    """委外工单"""
    __tablename__ = 'entrust_outsource_orders'
    __table_args__ = (
        UniqueConstraint('order_no', name='uk_entrust_order_no'),
        {'comment': '委外工单'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    request_id = Column(Integer, comment='询价单ID')
    quotation_id = Column(Integer, comment='报价单ID')
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    project_id = Column(Integer, comment='项目ID')
    part_id = Column(Integer, comment='零件ID')
    order_no = Column(String(64), nullable=False, comment='委外单号')
    process_name = Column(String(200), comment='工序名称')
    unit_price = Column(Numeric(14, 2), comment='单价')
    quantity = Column(Integer, nullable=False, default=1, comment='数量')
    total_amount = Column(Numeric(14, 2), comment='总金额')
    lead_time_days = Column(Integer, comment='交期(天)')
    plan_delivery_date = Column(DateTime, comment='计划交付日期')
    actual_delivery_date = Column(DateTime, comment='实际交付日期')
    status = Column(String(32), nullable=False, default='open', comment='生命周期：open/closed/cancelled/rejected')
    stage = Column(String(32), nullable=False, default='pending_accept', comment='阶段：pending_accept/accepted/material_receiving/producing/shipping/delivered')
    quality_status = Column(String(32), comment='质检状态：pending/pass/fail')
    remark = Column(Text, comment='备注')
    created_by = Column(BigInteger, comment='创建人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    outsource_type = Column(String(20), default='part', comment='委外类型：part-零件委外 operation-工序委外')


class EntrustFollowupTask(Base):
    """委外履约跟单任务（ERP 权威）"""

    __tablename__ = 'entrust_followup_tasks'
    __table_args__ = (
        UniqueConstraint('order_id', 'followup_type', name='uk_entrust_followup_order_type'),
        {'comment': '委外履约跟单任务'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    order_id = Column(Integer, nullable=False, comment='EO 委外工单 ID')
    order_no = Column(String(64), nullable=False, comment='EO 委外单号')
    supplier_id = Column(Integer, nullable=True, comment='加工方 ID')
    project_id = Column(Integer, nullable=True, comment='项目 ID')
    followup_type = Column(String(64), nullable=False, comment='跟单类型')
    status = Column(String(32), nullable=False, default='pending', comment='状态')
    due_at = Column(DateTime, nullable=True, comment='到期时间')
    last_notified_at = Column(DateTime, nullable=True, comment='最近通知时间')
    notify_count = Column(Integer, nullable=False, default=0, comment='通知次数')
    message = Column(Text, nullable=True, comment='跟单说明')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    closed_at = Column(DateTime, nullable=True, comment='关闭时间')
    remark = Column(Text, nullable=True, comment='备注')


class EntrustOrderPart(Base):
    """工单零件行"""
    __tablename__ = 'entrust_order_parts'
    __table_args__ = (
        UniqueConstraint('order_id', 'part_no', name='uk_ent_order_part'),
        {'comment': '工单零件行'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, nullable=False)
    part_no = Column(String(64), nullable=False)
    part_name = Column(String(255))
    mold_code = Column(String(64))
    order_qty = Column(Integer, nullable=False, default=1)
    processes_json = Column(JSONB)
    material_required = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.now)


class EntrustMaterialShipment(Base):
    """原料发货单（我方录入）"""
    __tablename__ = 'entrust_material_shipments'
    __table_args__ = {'comment': '原料发货单'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, nullable=False)
    shipment_no = Column(String(64), nullable=False)
    logistics_company = Column(String(128))
    tracking_no = Column(String(128))
    shipped_at = Column(DateTime)
    remark = Column(Text)
    created_by = Column(BigInteger)
    created_at = Column(DateTime, default=datetime.now)
    source_type = Column(String(32), nullable=False, default='material_stock', comment='供料来源：material_stock/semi_finished_stock/purchase_direct')
    ship_to_name = Column(String(255), comment='送货目标-公司名（采购直发时为加工商）')
    ship_to_address = Column(Text, comment='送货目标-完整地址')
    ship_to_contact = Column(String(64), comment='送货目标-联系人')
    ship_to_phone = Column(String(32), comment='送货目标-电话')
    delivery_status = Column(String(32), default='shipped', comment='发货状态：shipped=已发货/pending=待供应商发货')


class EntrustMaterialShipmentLine(Base):
    """原料发货明细"""
    __tablename__ = 'entrust_material_shipment_lines'
    __table_args__ = {'comment': '原料发货明细'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_id = Column(Integer, nullable=False)
    order_part_id = Column(Integer, nullable=False)
    qty = Column(Integer, nullable=False, default=1)
    receipt_status = Column(String(32), nullable=False, default='pending')
    received_qty = Column(Integer, nullable=False, default=0)
    received_at = Column(DateTime)
    problem_note = Column(Text)


class EntrustProductShipment(Base):
    """成品发货单（加工方）"""
    __tablename__ = 'entrust_product_shipments'
    __table_args__ = {'comment': '成品发货单'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, nullable=False)
    shipment_no = Column(String(64), nullable=False)
    logistics_company = Column(String(128))
    tracking_no = Column(String(128))
    ship_from = Column(Text)
    ship_to = Column(Text)
    shipped_at = Column(DateTime)
    status = Column(String(32), nullable=False, default='in_transit')
    outsource_type = Column(String(20), default='part', comment='委外类型：part/operation')
    arrival_status = Column(String(32), default='pending_arrival_confirm', comment='到货确认状态')
    arrival_confirmed_qty = Column(Integer, nullable=False, default=0, comment='累计到货确认数量')
    arrival_exception_qty = Column(Integer, nullable=False, default=0, comment='累计到货异常数量')
    inbound_received_qty = Column(Integer, nullable=False, default=0, comment='仓储已入库数量')
    return_qty = Column(Integer, nullable=False, default=0, comment='已退回数量')
    remark = Column(Text)
    created_by = Column(BigInteger)
    created_at = Column(DateTime, default=datetime.now)


class EntrustProductShipmentLine(Base):
    """成品发货明细"""
    __tablename__ = 'entrust_product_shipment_lines'
    __table_args__ = {'comment': '成品发货明细'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_id = Column(Integer, nullable=False)
    order_part_id = Column(Integer, nullable=False)
    part_no = Column(String(64), nullable=False)
    part_name = Column(String(255))
    mold_no = Column(String(64), comment='模具号')
    is_end_operation = Column(Boolean, comment='是否最后一道工序')
    qty = Column(Integer, nullable=False, default=1)
    arrival_confirmed_qty = Column(Integer, nullable=False, default=0, comment='累计到货确认数量')
    arrival_exception_qty = Column(Integer, nullable=False, default=0, comment='累计到货异常数量')
    inbound_received_qty = Column(Integer, nullable=False, default=0, comment='仓储已入库数量')
    return_qty = Column(Integer, nullable=False, default=0, comment='已退回数量')
    receipt_status = Column(String(32), nullable=False, default='pending')
    received_qty = Column(Integer, nullable=False, default=0)
    received_at = Column(DateTime)
    problem_note = Column(Text)


class EntrustAttachment(Base):
    """附件/图纸表"""
    __tablename__ = 'entrust_attachments'
    __table_args__ = {'comment': '附件/图纸表'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    related_type = Column(String(32), nullable=False, comment='关联类型：project/part/order')
    related_id = Column(Integer, nullable=False, comment='关联ID')
    file_name = Column(String(255), nullable=False, comment='文件名')
    file_path = Column(String(512), nullable=False, comment='文件路径')
    file_size = Column(Integer, comment='文件大小(字节)')
    mime_type = Column(String(128), comment='MIME类型')
    category = Column(String(64), comment='分类：drawing/document/photo')
    uploaded_by = Column(BigInteger, comment='上传人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustDrawing(Base):
    """图纸表（拆分后的零件子图）"""
    __tablename__ = 'entrust_drawings'
    __table_args__ = {'comment': '图纸表（拆分后的零件子图，支持多版本）'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    mold_code = Column(String(64), nullable=False, comment='模具编号 如 M250247-P6')
    part_code = Column(String(64), nullable=False, comment='零件编号 如 DIE-10, B03')
    file_name = Column(String(255), nullable=False, comment='文件名 如 DIE-10_v2.dwg')
    file_path = Column(String(512), nullable=False, comment='项目内相对路径或本地绝对路径')
    file_size_kb = Column(Integer, comment='文件大小(KB)')
    version = Column(Integer, nullable=False, default=1, comment='版本号')
    is_latest = Column(Boolean, nullable=False, default=True, comment='是否最新版')
    source_type = Column(String(32), default='auto_split', comment='来源：auto_split/manual/preview_image')
    split_at = Column(DateTime, comment='拆分/上传时间')
    file_3d = Column(String(512), comment='3D图纸相对路径（如 3D/M250238-P2.prt）')
    status = Column(String(32), default='available', comment='状态：available/unavailable')
    remark = Column(Text, comment='备注')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustChatSession(Base):
    """聊天会话表"""
    __tablename__ = 'entrust_chat_sessions'
    __table_args__ = (
        UniqueConstraint('our_user_id', 'supplier_id', name='uk_chat_session'),
        {'comment': '聊天会话表'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    our_user_id = Column(BigInteger, nullable=False, comment='我方用户ID')
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    supplier_user_id = Column(BigInteger, comment='加工方登录用户ID（冗余，避免join）')
    project_id = Column(Integer, comment='关联项目ID')
    request_id = Column(Integer, comment='关联询价单ID')
    status = Column(String(32), nullable=False, default='inquiring', comment='会话状态: inquiring/quoted/negotiating/confirmed/completed')
    last_message = Column(Text, comment='最后一条消息')
    last_message_type = Column(String(16), default='text', comment='最后消息类型')
    last_message_at = Column(DateTime, comment='最后消息时间')
    our_hidden = Column(Boolean, nullable=False, default=False, comment='我方是否隐藏此会话')
    supplier_hidden = Column(Boolean, nullable=False, default=False, comment='加工方是否隐藏此会话')
    is_pinned = Column(Boolean, nullable=False, default=False, comment='是否置顶')
    pinned_at = Column(DateTime, comment='置顶时间')
    our_unread = Column(Integer, nullable=False, default=0, comment='我方未读消息数')
    supplier_unread = Column(Integer, nullable=False, default=0, comment='加工方未读消息数')
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class EntrustChatMessage(Base):
    """聊天消息表"""
    __tablename__ = 'entrust_chat_messages'
    __table_args__ = {'comment': '聊天消息表'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, nullable=False, comment='会话ID')
    sender_type = Column(String(16), nullable=False, comment='发送方类型: our/supplier')
    sender_id = Column(BigInteger, nullable=False, comment='发送者user_id')
    content = Column(Text, nullable=False, comment='消息内容')
    message_type = Column(String(16), nullable=False, default='text', comment='消息类型: text/quotation/inquiry/file')
    extra_data = Column(JSONB, comment='扩展数据(卡片/文件元信息)')
    created_at = Column(DateTime, default=datetime.now)


class EntrustContractRecord(Base):
    """合同发送历史记录表"""
    __tablename__ = 'entrust_contract_records'
    __table_args__ = {'comment': '合同发送历史记录'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    inquiry_id = Column(Integer, nullable=False, comment='询价单ID')
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    recipient_email = Column(String(255), nullable=False, comment='收件邮箱')
    status = Column(String(16), nullable=False, default='sent', comment='状态：sent/failed')
    smtp_message_id = Column(String(255), comment='SMTP Message-ID')
    error_message = Column(Text, comment='失败原因')
    sent_at = Column(DateTime, default=datetime.now, comment='发送时间')
    created_by = Column(BigInteger, comment='操作人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustUploadBatch(Base):
    """委外Excel上传批次"""
    __tablename__ = 'entrust_upload_batches'
    __table_args__ = (
        UniqueConstraint('batch_no', name='uk_entrust_upload_batch_no'),
        {'comment': '委外Excel上传批次'},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_no = Column(String(64), nullable=False)
    outsource_type = Column(String(20), nullable=False, default='part', comment='part/operation')
    source_filename = Column(String(255))
    title = Column(String(255))
    status = Column(String(32), nullable=False, default='draft')
    project_id = Column(Integer)
    inquiry_id = Column(Integer)
    source_system = Column(String(32), comment='来源系统：mold-scheduling / excel_upload')
    remark = Column(Text)
    created_by = Column(BigInteger)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class EntrustUploadLine(Base):
    """委外上传明细行"""
    __tablename__ = 'entrust_upload_lines'
    __table_args__ = {'comment': '委外上传明细行'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(Integer, nullable=False)
    line_no = Column(Integer, nullable=False, default=0)
    mold_no = Column(String(64), nullable=False)
    mold_code_norm = Column(String(64))
    part_no = Column(String(64), nullable=False)
    part_name = Column(String(255))
    material = Column(String(100))
    length_val = Column(Numeric(14, 2))
    width_val = Column(Numeric(14, 2))
    height_val = Column(Numeric(14, 2))
    qty = Column(Numeric(10, 2), default=1)
    weight_kg = Column(Numeric(14, 3))
    heat_treatment = Column(String(100))
    accounting_process = Column(String(200))
    outsource_scope = Column(String(20))
    in_outsource_list = Column(Boolean, default=False)
    cost_matched = Column(Boolean, default=False)
    unit_price = Column(Numeric(14, 2))
    heat_treatment_fee = Column(Numeric(14, 2))
    processing_fee = Column(Numeric(14, 2))
    total_amount = Column(Numeric(14, 2))
    required_ship_date = Column(Date)
    required_receive_date = Column(Date)
    drawing_id = Column(Integer)
    excel_json = Column(JSONB)
    # 排产直推字段
    callback_ref = Column(String(128), comment='排产侧关联键（幂等去重）')
    is_first_operation = Column(Boolean, comment='是否第一道工序')
    is_end_operation = Column(Boolean, comment='是否最后一道工序')
    outbound_source_type = Column(String(32), comment='material/semi_finished')
    completed_operations = Column(JSONB, comment='已完成工序')
    pending_operations = Column(JSONB, comment='待加工工序')
    outsource_operations = Column(JSONB, comment='委外工序')
    remark = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)



class EntrustException(Base):
    """异常上报表"""
    __tablename__ = 'entrust_exceptions'
    __table_args__ = {'comment': '异常上报表'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, nullable=False, comment='关联工单ID')
    mold_code = Column(String(64), comment='模具编号')
    part_no = Column(String(64), comment='关联零件编号')
    exception_type = Column(String(32), nullable=False, comment='异常类型')
    severity = Column(String(16), nullable=False, default='normal', comment='严重程度')
    title = Column(String(255), nullable=False, comment='异常标题')
    description = Column(Text, comment='详细描述')
    stage = Column(String(32), comment='所处阶段: receiving/producing/shipping')
    reporter_name = Column(String(64), comment='上报人')
    reporter_contact = Column(String(64), comment='联系方式')
    images = Column(JSONB, default=list, comment='图片列表')
    new_deadline = Column(Date, comment='延期后的新交期(延期类型专用)')
    reporter_role = Column(String(16), nullable=False, default='processor', comment='上报方角色')
    status = Column(String(32), nullable=False, default='open', comment='状态')
    resolution = Column(Text, comment='处理结果')
    resolved_by = Column(BigInteger, comment='处理人')
    resolved_at = Column(DateTime, comment='处理时间')
    created_by = Column(BigInteger, comment='创建人')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustProductionProgress(Base):
    """生产进度上报"""
    __tablename__ = 'entrust_production_progress'
    __table_args__ = {'comment': '生产进度上报'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, nullable=False, comment='工单ID')
    order_part_id = Column(Integer, comment='工单零件行ID')
    part_no = Column(String(64), comment='零件编号')
    part_name = Column(String(255), comment='零件名称')
    status = Column(String(32), nullable=False, default='pending', comment='状态: pending/in_progress/completed')
    progress_pct = Column(Integer, nullable=False, default=0, comment='进度百分比(0-100)')
    remark = Column(Text, comment='备注')
    reported_by = Column(BigInteger, comment='上报人ID')
    reported_at = Column(DateTime, comment='上报时间')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')


class EntrustOperationLog(Base):
    """操作日志（不可编辑/删除）"""
    __tablename__ = 'entrust_operation_logs'
    __table_args__ = {'comment': '操作日志'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, comment='关联工单ID')
    target_type = Column(String(32), nullable=False, default='order', comment='目标类型: order/part/shipment/exception/progress')
    target_id = Column(Integer, comment='目标ID')
    action = Column(String(64), nullable=False, comment='动作')
    detail = Column(Text, comment='操作描述')
    change_before = Column(Text, comment='变更前')
    change_after = Column(Text, comment='变更后')
    operator_id = Column(BigInteger, comment='操作人ID')
    operator_name = Column(String(64), comment='操作人姓名')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')


class EntrustSupplierTodo(Base):
    """加工商统一待办（AI Agent 驱动的任务下发）"""

    __tablename__ = 'entrust_supplier_todos'
    __table_args__ = {'comment': '加工商统一待办'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    supplier_id = Column(Integer, nullable=False, comment='加工方ID')
    todo_type = Column(String(64), nullable=False, comment='待办类型: inquiry_response/order_accept/followup_response/progress_report/material_receipt_confirm')
    title = Column(String(255), nullable=False, comment='标题')
    description = Column(Text, comment='描述')
    ref_type = Column(String(64), comment='关联类型: invitation/order/followup')
    ref_id = Column(Integer, comment='关联ID')
    status = Column(String(32), nullable=False, default='pending', comment='状态: pending/completed/expired/cancelled')
    due_at = Column(DateTime, comment='截止时间')
    remind_after_hours = Column(Integer, comment='催单间隔（小时），超时未回复自动提醒')
    remind_count = Column(Integer, nullable=False, default=0, comment='已提醒次数')
    last_reminded_at = Column(DateTime, comment='最近提醒时间')
    payload = Column(JSONB, comment='业务上下文快照')
    response_data = Column(JSONB, comment='加工商回复内容')
    created_by = Column(BigInteger, comment='创建人（采购人员user_id）')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    completed_at = Column(DateTime, comment='完成时间')
    bell_seen = Column(Boolean, nullable=False, default=False, comment='铃铛已读（点击铃铛后标记，新待办仍为未读）')


class EntrustAgentNotification(Base):
    """AI 对话通知（加工商操作结果同步给采购人员）"""

    __tablename__ = 'entrust_agent_notifications'
    __table_args__ = {'comment': 'AI对话通知'}

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_user_id = Column(BigInteger, nullable=False, comment='目标采购人员user_id')
    supplier_id = Column(Integer, comment='加工方ID')
    supplier_name = Column(String(128), comment='加工方名称')
    notification_type = Column(String(64), nullable=False, comment='通知类型: quotation_submitted/order_accepted/order_rejected/followup_responded/progress_reported/material_received')
    title = Column(String(255), nullable=False, comment='通知标题')
    message = Column(Text, comment='通知内容')
    payload = Column(JSONB, comment='附加数据（含uiActions下一步按钮）')
    status = Column(String(16), nullable=False, default='unread', comment='状态: unread/read')
    session_id = Column(String(64), comment='关联会话ID（可选）')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    read_at = Column(DateTime, comment='阅读时间')
