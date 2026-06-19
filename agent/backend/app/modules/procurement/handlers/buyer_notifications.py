"""采购侧供应商订单提醒事件处理。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_quote_message as _buyer_quote_message,
)
from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_quote_notification as _buyer_quote_notification,
)
from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_supplier_order_published_message as _buyer_supplier_order_published_message,
)
from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_supplier_order_published_notification as _buyer_supplier_order_published_notification,
)
from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_supplier_reply_message as _buyer_supplier_reply_message,
)
from backend.app.modules.procurement.adapters.buyer_notification_payloads import (
    buyer_supplier_reply_notification as _buyer_supplier_reply_notification,
)
from backend.app.modules.procurement.adapters.shipment_notification_payloads import (
    buyer_supplier_order_shipment_message as _buyer_supplier_order_shipment_message,
)
from backend.app.modules.procurement.adapters.shipment_notification_payloads import (
    buyer_supplier_order_shipment_notification as _buyer_supplier_order_shipment_notification,
)
from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent
from backend.app.modules.procurement.handlers.buyer_notification_sessions import (
    buyer_notification_target_user_ids as _buyer_notification_target_user_ids,
)
from backend.app.modules.procurement.handlers.buyer_notification_sessions import (
    notify_buyer_quote_received_for_user as _notify_buyer_quote_received_for_user,
)
from backend.app.modules.procurement.handlers.buyer_notification_sessions import (
    notify_buyer_supplier_order_for_user as _notify_buyer_supplier_order_for_user,
)
from backend.app.modules.procurement.handlers.buyer_notification_sessions import (
    notify_buyer_supplier_reply_received_for_user as _notify_buyer_supplier_reply_received_for_user,
)


async def handle_order_published(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_order_published(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_quote_submitted(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_quote_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_supplier_reply_received(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_reply_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
    )


async def handle_supplier_exception_reported(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    exception = event.payload.get("exception")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_reply_received(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        exception=exception if isinstance(exception, dict) else None,
    )


async def handle_supplier_shipment_recorded(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    shipment = event.payload.get("shipment")
    erp_result = event.payload.get("erpResult")
    if not isinstance(assignment, dict):
        return
    await notify_buyer_supplier_order_shipment(
        session_state=context.session_state,
        event_store=context.event_store,
        order=assignment,
        shipment_payload=shipment if isinstance(shipment, dict) else {},
        erp_result=erp_result if isinstance(erp_result, dict) else {},
    )


async def notify_buyer_supplier_order_published(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
) -> None:
    if session_state is None or event_store is None or assignment.get("status") != "published":
        return
    notification = _buyer_supplier_order_published_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_order_published_message(notification),
        )
async def notify_buyer_quote_received(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_quote_notification(assignment)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_quote_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
            message_content=_buyer_quote_message(notification),
        )


async def notify_buyer_supplier_reply_received(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    exception: dict[str, Any] | None = None,
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_supplier_reply_notification(assignment, exception=exception)
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_reply_received_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            notification=notification,
            message_content=_buyer_supplier_reply_message(notification),
        )
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=assignment,
            notification=notification,
            message_content=_buyer_supplier_reply_message(notification),
        )


async def notify_buyer_supplier_order_shipment(
    *,
    session_state: Any,
    event_store: Any,
    order: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> None:
    if session_state is None or event_store is None:
        return
    notification = _buyer_supplier_order_shipment_notification(
        order,
        shipment_payload,
        erp_result,
    )
    if notification is None:
        return
    for target_user_id in await _buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=notification.get("buyerUserId"),
    ):
        await _notify_buyer_supplier_order_for_user(
            session_state=session_state,
            event_store=event_store,
            user_id=target_user_id,
            assignment=order,
            notification=notification,
            message_content=_buyer_supplier_order_shipment_message(notification),
        )
