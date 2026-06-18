"""采购模块核心契约。"""

from backend.app.modules.procurement.core.dispatcher import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
    ProcurementEventDispatchResult,
)
from backend.app.modules.procurement.core.events import (
    DomainEvent,
    ProcurementEventType,
    procurement_order_published_event,
    supplier_exception_reported_event,
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_order_shipment_recorded_event,
    supplier_quote_submitted_event,
    supplier_reply_timed_out_event,
)

__all__ = [
    "DomainEvent",
    "ProcurementEventContext",
    "ProcurementEventDispatchResult",
    "ProcurementEventDispatcher",
    "ProcurementEventType",
    "procurement_order_published_event",
    "supplier_exception_reported_event",
    "supplier_order_accepted_event",
    "supplier_order_rejected_event",
    "supplier_order_shipment_recorded_event",
    "supplier_quote_submitted_event",
    "supplier_reply_timed_out_event",
]
