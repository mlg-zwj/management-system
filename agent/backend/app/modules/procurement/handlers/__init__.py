"""采购事件 handler 注册。"""

from __future__ import annotations

from backend.app.modules.procurement.core.dispatcher import ProcurementEventDispatcher

from . import (
    buyer_notifications,
    erp_callbacks,
    followup,
    supplier_sessions,
    supplier_tasks,
    trace_projection,
    warehouse_notifications,
)


def build_procurement_event_dispatcher() -> ProcurementEventDispatcher:
    dispatcher = ProcurementEventDispatcher()
    for event_type in (
        "ProcurementOrderPublished",
        "SupplierQuoteSubmitted",
        "SupplierOrderAccepted",
        "SupplierOrderRejected",
        "SupplierReplyTimedOut",
        "SupplierShipmentRecorded",
        "SupplierExceptionReported",
    ):
        dispatcher.register(event_type, trace_projection.handle_procurement_event_trace)
    dispatcher.register("ProcurementOrderPublished", supplier_sessions.handle_order_published)
    dispatcher.register("ProcurementOrderPublished", buyer_notifications.handle_order_published)
    dispatcher.register("ProcurementOrderPublished", supplier_tasks.handle_order_published)
    dispatcher.register("ProcurementOrderPublished", erp_callbacks.handle_order_published)

    dispatcher.register("SupplierQuoteSubmitted", buyer_notifications.handle_quote_submitted)
    dispatcher.register("SupplierQuoteSubmitted", supplier_sessions.handle_supplier_order_changed)
    dispatcher.register("SupplierQuoteSubmitted", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierOrderAccepted", buyer_notifications.handle_supplier_reply_received)
    dispatcher.register("SupplierOrderAccepted", supplier_sessions.handle_supplier_order_changed)
    dispatcher.register("SupplierOrderAccepted", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierOrderAccepted", followup.handle_supplier_order_accepted)
    dispatcher.register("SupplierOrderRejected", buyer_notifications.handle_supplier_reply_received)
    dispatcher.register("SupplierOrderRejected", supplier_sessions.handle_supplier_order_changed)
    dispatcher.register("SupplierOrderRejected", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierOrderRejected", followup.handle_supplier_order_rejected)
    dispatcher.register("SupplierReplyTimedOut", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierReplyTimedOut", followup.handle_supplier_reply_timed_out)
    dispatcher.register(
        "SupplierShipmentRecorded",
        buyer_notifications.handle_supplier_shipment_recorded,
    )
    dispatcher.register(
        "SupplierShipmentRecorded",
        supplier_sessions.handle_supplier_shipment_recorded,
    )
    dispatcher.register("SupplierShipmentRecorded", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierShipmentRecorded", followup.handle_supplier_shipment_recorded)
    dispatcher.register(
        "SupplierShipmentRecorded",
        warehouse_notifications.handle_supplier_shipment_recorded,
    )
    dispatcher.register(
        "SupplierExceptionReported",
        buyer_notifications.handle_supplier_exception_reported,
    )
    dispatcher.register(
        "SupplierExceptionReported",
        supplier_sessions.handle_supplier_exception_reported,
    )
    dispatcher.register("SupplierExceptionReported", supplier_tasks.handle_supplier_order_changed)
    dispatcher.register("SupplierExceptionReported", followup.handle_supplier_exception_reported)
    return dispatcher


__all__ = ["build_procurement_event_dispatcher"]
