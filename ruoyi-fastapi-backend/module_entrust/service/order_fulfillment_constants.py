"""工单履约 — 状态/阶段常量"""

ORDER_STATUS_OPEN = 'open'
ORDER_STATUS_CLOSED = 'closed'
ORDER_STATUS_CANCELLED = 'cancelled'
ORDER_STATUS_REJECTED = 'rejected'

ORDER_STAGES = (
    'pending_accept',
    'accepted',
    'material_receiving',
    'producing',
    'shipping',
    'delivered',
)

ACTIVE_ORDER_STATUSES = (ORDER_STATUS_OPEN,)

QUOTE_META_PART_NO = '__QUOTE_META__'
