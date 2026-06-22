"""供应商跟单订单会话投影。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from backend.app.agent.role_profiles import role_state_payload
from backend.app.modules.procurement.adapters import (
    supplier_followup_notification_payloads,
)
from backend.app.modules.procurement.adapters.supplier_resident_presentation import (
    supplier_resident_presentation,
)
from backend.app.services.session_state import SessionSnapshot

PublishEvent = Callable[..., Awaitable[None]]


async def upsert_supplier_order_followup_session(
    *,
    resident: SessionSnapshot,
    assignment: dict[str, Any],
    action_payload: dict[str, Any],
    idempotency_key: str,
    content: str,
    event_at: str,
    trace_id: str,
    session_state: Any,
    publish: PublishEvent,
) -> tuple[dict[str, Any] | None, bool]:
    state = dict(resident.state or {})
    try:
        order_session = await session_state.ensure_supplier_order_followup_session(
            user_id=resident.user_id,
            assignment=assignment,
            extra_state={
                **role_state_payload("supplier"),
                **supplier_resident_presentation.partner_state_from_resident(state),
            },
        )
    except ValueError:
        return None, False
    return await update_order_followup_session(
        order_session=order_session,
        assignment=assignment,
        action_payload=action_payload,
        idempotency_key=idempotency_key,
        content=content,
        event_at=event_at,
        trace_id=trace_id,
        session_state=session_state,
        publish=publish,
    )


async def update_order_followup_session(
    *,
    order_session: SessionSnapshot,
    assignment: dict[str, Any],
    action_payload: dict[str, Any],
    idempotency_key: str,
    content: str,
    event_at: str,
    trace_id: str,
    session_state: Any,
    publish: PublishEvent,
) -> tuple[dict[str, Any], bool]:
    order_state = dict(order_session.state or {})
    order_messages = supplier_followup_notification_payloads.list_dicts(
        order_state.get("messages"),
    )
    order_already_recorded = supplier_followup_notification_payloads.has_followup_message(
        order_messages,
        idempotency_key,
    )
    order_message = supplier_followup_notification_payloads.followup_message_record(
        assignment_id=str(assignment.get("id") or ""),
        action_payload=action_payload,
        idempotency_key=idempotency_key,
        content=content,
        event_at=event_at,
    )
    projection = supplier_followup_notification_payloads.order_followup_projection(
        state=order_state,
        assignment=assignment,
        message=order_message,
        already_recorded=order_already_recorded,
    )
    updated_order_session = await session_state.patch_state(
        str(order_session.id),
        projection,
    )
    summary = supplier_resident_presentation.order_followup_session_summary(
        session_id=updated_order_session.id,
        title=updated_order_session.title,
        assignment=assignment,
        event_at=event_at,
    )
    if not order_already_recorded:
        await publish(
            "message.assistant.created",
            snapshot=updated_order_session,
            trace_id=trace_id,
            payload=order_message,
        )
    return summary, not order_already_recorded
