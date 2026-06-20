"""采购事件 handler 注册。"""

from __future__ import annotations

import logging
from importlib import import_module
from typing import Any, get_args

from backend.app.modules.procurement.core.dispatcher import (
    ProcurementEventDispatcher,
    ProcurementEventHandler,
)
from backend.app.modules.procurement.core.events import ProcurementEventType

logger = logging.getLogger(__name__)

HandlerSpec = tuple[str, str, str]

TRACE_HANDLER: tuple[str, str] = ("trace_projection", "handle_procurement_event_trace")

DEFAULT_HANDLER_SPECS: tuple[HandlerSpec, ...] = (
    ("ProcurementOrderPublished", "supplier_sessions", "handle_order_published"),
    ("ProcurementOrderPublished", "buyer_notifications", "handle_order_published"),
    ("ProcurementOrderPublished", "supplier_tasks", "handle_order_published"),
    ("ProcurementOrderPublished", "erp_callbacks", "handle_order_published"),
    ("SupplierQuoteSubmitted", "buyer_notifications", "handle_quote_submitted"),
    ("SupplierQuoteSubmitted", "supplier_sessions", "handle_supplier_order_changed"),
    ("SupplierQuoteSubmitted", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierOrderAccepted", "buyer_notifications", "handle_supplier_reply_received"),
    ("SupplierOrderAccepted", "supplier_sessions", "handle_supplier_order_changed"),
    ("SupplierOrderAccepted", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierOrderAccepted", "followup", "handle_supplier_order_accepted"),
    ("SupplierOrderRejected", "buyer_notifications", "handle_supplier_reply_received"),
    ("SupplierOrderRejected", "supplier_sessions", "handle_supplier_order_changed"),
    ("SupplierOrderRejected", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierOrderRejected", "followup", "handle_supplier_order_rejected"),
    ("SupplierReplyTimedOut", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierReplyTimedOut", "followup", "handle_supplier_reply_timed_out"),
    ("SupplierShipmentRecorded", "buyer_notifications", "handle_supplier_shipment_recorded"),
    ("SupplierShipmentRecorded", "supplier_sessions", "handle_supplier_shipment_recorded"),
    ("SupplierShipmentRecorded", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierShipmentRecorded", "followup", "handle_supplier_shipment_recorded"),
    ("SupplierShipmentRecorded", "warehouse_notifications", "handle_supplier_shipment_recorded"),
    ("SupplierExceptionReported", "buyer_notifications", "handle_supplier_exception_reported"),
    ("SupplierExceptionReported", "supplier_sessions", "handle_supplier_exception_reported"),
    ("SupplierExceptionReported", "supplier_tasks", "handle_supplier_order_changed"),
    ("SupplierExceptionReported", "followup", "handle_supplier_exception_reported"),
)


def build_procurement_event_dispatcher(
    *,
    event_logger: logging.Logger | None = None,
) -> ProcurementEventDispatcher:
    log = event_logger or logger
    dispatcher = ProcurementEventDispatcher()
    trace_handler = _load_handler(*TRACE_HANDLER, logger=log)
    if trace_handler is not None:
        for event_type in get_args(ProcurementEventType):
            dispatcher.register(event_type, trace_handler)
    for event_type, module_name, handler_name in DEFAULT_HANDLER_SPECS:
        handler = _load_handler(module_name, handler_name, logger=log)
        if handler is not None:
            dispatcher.register(event_type, handler)
    return dispatcher


def _load_handler(
    module_name: str,
    handler_name: str,
    *,
    logger: logging.Logger,
) -> ProcurementEventHandler | None:
    try:
        module = import_module(f"{__name__}.{module_name}")
        handler: Any = getattr(module, handler_name)
    except Exception:  # noqa: BLE001 - 单个 handler 注册失败不应阻断其它事件来源。
        logger.exception(
            "procurement_event_handler_registration_failed",
            extra={"handler_module": module_name, "handler": handler_name},
        )
        return None
    return handler if callable(handler) else None


__all__ = ["build_procurement_event_dispatcher"]
