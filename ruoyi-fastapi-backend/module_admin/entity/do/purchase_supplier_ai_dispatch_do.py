from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PurchaseSupplierAiDispatch(Base):
    """Supplier-side AI dispatch lifecycle for ERP purchase sources."""

    __tablename__ = 'purchase_supplier_ai_dispatch'
    __table_args__ = {'comment': '采购供应商 AI 派发任务表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    source_type = Column(String(50), nullable=False, comment='来源类型：purchase_order/split_group/purchase_request')
    source_id = Column(BigInteger, nullable=False, comment='ERP 来源单据 ID')
    source_no = Column(String(100), nullable=True, comment='ERP 来源单据编号')
    supplier_id = Column(BigInteger, nullable=False, comment='供应商 partner.id')
    supplier_code = Column(String(100), nullable=True, comment='供应商编码快照')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称快照')
    stage = Column(String(30), nullable=False, default='quote', comment='阶段：quote/accept/followup')
    status = Column(String(50), nullable=False, default='quote_pending', comment='当前状态')
    priority_index = Column(Integer, nullable=True, default=0, comment='供应商派发优先级')
    payload = Column(JSONB, nullable=True, default=dict, comment='派发给供应商的订单内容快照')
    reply = Column(JSONB, nullable=True, comment='供应商最新回复或报价内容')
    published_at = Column(DateTime, nullable=True, comment='派发时间')
    replied_at = Column(DateTime, nullable=True, comment='供应商回复时间')
    deadline_at = Column(DateTime, nullable=True, comment='响应截止时间')
    expired_at = Column(DateTime, nullable=True, comment='过期时间')
    submitted_to_erp_at = Column(DateTime, nullable=True, comment='提交回 ERP 时间')
    closed_at = Column(DateTime, nullable=True, comment='关闭时间')
    closed_reason = Column(String(500), nullable=True, comment='关闭原因')
    external_order_id = Column(String(100), nullable=True, comment='外部采购 AI 订单 ID')
    external_session_id = Column(String(100), nullable=True, comment='外部采购 AI 会话 ID')
    remark = Column(String(500), nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')


class PurchaseSupplierAiMessage(Base):
    """Messages and event snapshots under a supplier AI dispatch."""

    __tablename__ = 'purchase_supplier_ai_message'
    __table_args__ = {'comment': '采购供应商 AI 派发消息表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    dispatch_id = Column(BigInteger, nullable=False, comment='purchase_supplier_ai_dispatch.id')
    external_session_id = Column(String(100), nullable=True, comment='外部采购 AI 会话 ID')
    external_message_id = Column(String(100), nullable=True, comment='外部消息 ID')
    event_type = Column(String(50), nullable=True, comment='事件类型：message/status_change/callback/snapshot')
    role = Column(String(30), nullable=False, comment='角色：supplier/procurement/ai/system')
    content = Column(Text, nullable=True, comment='消息内容')
    payload = Column(JSONB, nullable=True, comment='消息或事件原始载荷')
    sender_user_id = Column(BigInteger, nullable=True, comment='发送人用户 ID')
    sender_name = Column(String(100), nullable=True, comment='发送人名称')
    sequence_no = Column(Integer, nullable=True, default=0, comment='消息顺序号')
    occurred_at = Column(DateTime, nullable=True, comment='业务发生时间')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
