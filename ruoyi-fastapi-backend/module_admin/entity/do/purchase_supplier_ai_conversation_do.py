from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text, UniqueConstraint

from config.database import Base


class PurchaseSupplierAiConversationIndex(Base):
    """Local visibility and unread index for external procurement AI conversations."""

    __tablename__ = 'purchase_supplier_ai_conversation_index'
    __table_args__ = (
        UniqueConstraint('external_session_id', name='uk_purchase_supplier_ai_conv_session'),
        {'comment': '采购供应商 AI 会话索引表'},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    external_session_id = Column(String(100), nullable=False, comment='外部 AI 会话 ID')
    external_order_id = Column(String(100), nullable=True, comment='外部 AI 订单 ID')
    external_inquiry_id = Column(String(100), nullable=True, comment='外部询价单号')
    request_key = Column(String(200), nullable=True, comment='外部请求键')
    external_provider = Column(String(50), nullable=True, default='aiduihua', comment='外部提供方')
    biz_stage = Column(String(30), nullable=True, comment='业务阶段')
    group_id = Column(BigInteger, nullable=True, comment='采购决策分组 ID')
    group_no = Column(String(100), nullable=True, comment='采购决策分组号')
    order_id = Column(BigInteger, nullable=True, comment='采购订单 ID')
    order_no = Column(String(100), nullable=True, comment='采购订单号')
    supplier_id = Column(BigInteger, nullable=True, comment='供应商 ID')
    supplier_code = Column(String(100), nullable=True, comment='供应商编码')
    supplier_name = Column(String(200), nullable=True, comment='供应商名称')
    status = Column(String(50), nullable=True, comment='外部采购状态')
    last_message_preview = Column(Text, nullable=True, comment='最后消息摘要')
    last_message_at = Column(DateTime, nullable=True, comment='最后消息时间')
    unread_count_buyer = Column(Integer, nullable=False, default=0, comment='采购方未读数')
    unread_count_supplier = Column(Integer, nullable=False, default=0, comment='供应商未读数')
    supplier_visible = Column(Integer, nullable=False, default=1, comment='供应商侧是否可见')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(Integer, nullable=False, default=0, comment='软删除标记')
