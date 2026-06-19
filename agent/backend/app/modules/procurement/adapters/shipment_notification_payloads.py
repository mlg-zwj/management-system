"""供应商发货通知 payload 兼容出口。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_shipment_notification_payloads import (
    buyer_supplier_order_shipment_message,
    buyer_supplier_order_shipment_notification,
)
from backend.app.modules.procurement.adapters.supplier_shipment_notification_payloads import (
    supplier_shipment_message,
)
from backend.app.modules.procurement.adapters.warehouse_arrival_notification_payloads import (
    warehouse_arrival_message,
    warehouse_arrival_notification,
)

__all__ = [
    "buyer_supplier_order_shipment_message",
    "buyer_supplier_order_shipment_notification",
    "supplier_shipment_message",
    "warehouse_arrival_message",
    "warehouse_arrival_notification",
]
