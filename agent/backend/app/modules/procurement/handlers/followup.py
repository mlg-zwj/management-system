"""采购跟单事件处理扩展点。"""

from __future__ import annotations

from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent


async def handle_supplier_order_accepted(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context


async def handle_supplier_order_rejected(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context


async def handle_supplier_reply_timed_out(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context


async def handle_supplier_shipment_recorded(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context


async def handle_supplier_exception_reported(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context

