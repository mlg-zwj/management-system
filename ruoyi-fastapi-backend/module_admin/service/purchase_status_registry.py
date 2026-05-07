class PurchaseStatusRegistry:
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
