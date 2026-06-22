"""供应商订单 API 的领域事件派发。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.core import (
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_quote_submitted_event,
)

SUPPLIER_API_EVENT_SOURCE = "api.procurement_orders"


async def dispatch_supplier_reply_events(
    *,
    result: dict[str, Any],
    session_state: Any,
    event_store: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> None:
    actor = api_context.actor_payload(current_user, erp_user)
    if result.get("status") == "quoted":
        await api_context.dispatch_supplier_status_event(
            supplier_quote_submitted_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            ),
            session_state=session_state,
            event_store=event_store,
        )
    elif result.get("status") in {"accepted", "rejected"}:
        event = (
            supplier_order_accepted_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            )
            if result.get("status") == "accepted"
            else supplier_order_rejected_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            )
        )
        await api_context.dispatch_supplier_status_event(
            event,
            session_state=session_state,
            event_store=event_store,
        )
    next_assignment = result.get("nextAssignment")
    if isinstance(next_assignment, dict):
        await dispatch_next_assignment_published(
            next_assignment=next_assignment,
            session_state=session_state,
            event_store=event_store,
            actor=actor,
        )


async def dispatch_next_assignment_published(
    *,
    next_assignment: dict[str, Any],
    session_state: Any,
    event_store: Any,
    actor: dict[str, Any],
) -> None:
    await api_context.dispatch_order_published(
        session_state=session_state,
        event_store=event_store,
        assignment=next_assignment,
        actor=actor,
        source=SUPPLIER_API_EVENT_SOURCE,
    )
