class PurchaseStatusRegistry:
    REQUEST_STATUS_PENDING = 0
    REQUEST_STATUS_APPROVED = 1
    REQUEST_STATUS_PURCHASING = 2
    REQUEST_STATUS_FINISHED = 3
    REQUEST_STATUS_CANCELLED = 4

    GROUP_STATUS_PENDING_SUPPLIER_CONFIRM = 'pending_supplier_confirm'
    GROUP_STATUS_PENDING_DELIVERY_CONFIRM = 'pending_delivery_confirm'
    GROUP_STATUS_PENDING_PRICING_CONFIRM = 'pending_pricing_confirm'
    GROUP_STATUS_DECISION_CONFIRMED = 'decision_confirmed'
    GROUP_STATUS_ORDERED = 'ordered'
    GROUP_STATUS_RECONFIRM_REQUIRED = 'reconfirm_required'
    GROUP_STATUS_SUPPLIER_REJECTED = 'supplier_rejected'
    GROUP_STATUS_PENDING_TRANSFER = 'pending_transfer'

    ORDER_STATUS_PENDING = 0
    ORDER_STATUS_CONFIRMED = 1
    ORDER_STATUS_PARTIAL_INBOUND = 2
    ORDER_STATUS_FINISHED = 3
    ORDER_STATUS_CANCELLED = 4

    SUPPLIER_CONFIRM_STATUS_PENDING = 0
    SUPPLIER_CONFIRM_STATUS_ACCEPTED = 1
    SUPPLIER_CONFIRM_STATUS_REJECTED = 2

    DELIVERY_STATUS_SHIPPING = 'shipping'
    DELIVERY_STATUS_PARTIAL_RECEIVED = 'partial_received'
    DELIVERY_STATUS_RECEIVED = 'received'
    DELIVERY_STATUS_CANCELLED = 'cancelled'

    ARRIVAL_STATUS_PENDING = 'pending_arrival_confirm'
    ARRIVAL_STATUS_PARTIAL = 'partial_arrival_confirmed'
    ARRIVAL_STATUS_CONFIRMED = 'arrival_confirmed'
    ARRIVAL_STATUS_CANCELLED = 'cancelled'

    INBOUND_STATUS_PENDING = 0
    INBOUND_STATUS_FINISHED = 1
    INBOUND_STATUS_CANCELLED = 2
    REQUEST_STATUS_LABELS = {
        0: '待审批',
        1: '已审批',
        2: '采购中',
        3: '已完成',
        4: '已取消',
    }

    SPLIT_GROUP_STATUS_LABELS = {
        'pending_supplier_confirm': '待确认供应商',
        'pending_delivery_confirm': '待确认区域/交期',
        'pending_pricing_confirm': '待确认定价',
        'decision_confirmed': '决策已完成',
        'ordered': '已生成采购订单',
        'reconfirm_required': '待重新确认',
    }

    ORDER_STATUS_LABELS = {
        0: '待确认',
        1: '已确认',
        2: '部分入库',
        3: '已完成',
        4: '已取消',
    }

    SUPPLIER_CONFIRM_STATUS_LABELS = {
        0: '待接单',
        1: '已接单',
        2: '已拒绝',
    }

    DELIVERY_STATUS_LABELS = {
        'shipping': '发货中',
        'partial_received': '部分收货',
        'received': '已收货',
        'cancelled': '已取消',
    }

    ARRIVAL_STATUS_LABELS = {
        'pending_arrival_confirm': '待到货确认',
        'partial_arrival_confirmed': '部分到货确认',
        'arrival_confirmed': '到货确认完成',
        'cancelled': '已取消',
    }

    INBOUND_STATUS_LABELS = {
        0: '待入库',
        1: '已入库',
        2: '已取消',
    }

    @staticmethod
    def _normalize_int(value) -> int | None:
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _normalize_text(value) -> str:
        return str(value or '').strip()

    @classmethod
    def label_request_status(cls, value) -> str:
        normalized = cls._normalize_int(value)
        return cls.REQUEST_STATUS_LABELS.get(normalized, str(value or '-'))

    @classmethod
    def label_split_group_status(cls, value) -> str:
        normalized = cls._normalize_text(value)
        return cls.SPLIT_GROUP_STATUS_LABELS.get(normalized, normalized or '-')

    @classmethod
    def label_order_status(cls, value) -> str:
        normalized = cls._normalize_int(value)
        return cls.ORDER_STATUS_LABELS.get(normalized, str(value or '-'))

    @classmethod
    def label_supplier_confirm_status(cls, value) -> str:
        normalized = cls._normalize_int(value)
        return cls.SUPPLIER_CONFIRM_STATUS_LABELS.get(normalized, str(value or '-'))

    @classmethod
    def label_delivery_status(cls, value) -> str:
        normalized = cls._normalize_text(value)
        return cls.DELIVERY_STATUS_LABELS.get(normalized, normalized or '-')

    @classmethod
    def label_arrival_status(cls, value) -> str:
        normalized = cls._normalize_text(value)
        return cls.ARRIVAL_STATUS_LABELS.get(normalized, normalized or '-')

    @classmethod
    def label_inbound_status(cls, value) -> str:
        normalized = cls._normalize_int(value)
        return cls.INBOUND_STATUS_LABELS.get(normalized, str(value or '-'))
