"""供应商跟单通知会话投影。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from backend.app.agent.role_profiles import role_state_payload
from backend.app.modules.procurement.adapters import (
    supplier_followup_notification_payloads,
)
from backend.app.modules.procurement.adapters.supplier_resident_presentation import (
    supplier_resident_presentation,
)
from backend.app.services.session_state import SessionSnapshot

GetSupplierOrderById = Callable[..., Awaitable[dict[str, Any] | None]]
PublishEvent = Callable[..., Awaitable[None]]


async def notify_supplier_followup_request(
    *,
    action_payload: dict[str, Any],
    result: dict[str, Any],
    trace_id: str,
    session_state: Any,
    get_supplier_order_by_id: GetSupplierOrderById,
    publish: PublishEvent,
) -> None:
    order_supplier_id = (
        supplier_followup_notification_payloads.followup_order_supplier_id(
            action_payload,
        )
    )
    if not order_supplier_id:
        return
    try:
        assignment = await get_supplier_order_by_id(
            order_supplier_id=order_supplier_id,
            active_only=True,
        )
    except (TypeError, ValueError):
        return
    if assignment is None:
        return

    residents = await supplier_followup_residents(
        session_state=session_state,
        assignment=assignment,
    )
    if not residents:
        return

    idempotency_key = str(
        result.get("idempotencyKey") or action_payload.get("eventId") or "",
    ).strip()
    content = supplier_resident_presentation.followup_request_message(
        assignment,
        action_payload,
    )
    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        await notify_supplier_resident_followup(
            resident=resident,
            assignment=assignment,
            action_payload=action_payload,
            result=result,
            idempotency_key=idempotency_key,
            content=content,
            trace_id=trace_id,
            session_state=session_state,
            publish=publish,
        )


async def supplier_followup_residents(
    *,
    session_state: Any,
    assignment: dict[str, Any],
) -> list[SessionSnapshot]:
    residents: list[SessionSnapshot] = []
    supplier_auth_user_id = assignment.get("supplierAuthUserId")
    if supplier_auth_user_id:
        try:
            user = await session_state.ensure_auth_user_identity(
                UUID(str(supplier_auth_user_id)),
            )
        except ValueError:
            user = None
        if user is not None:
            residents.append(
                await session_state.ensure_supplier_resident_session(user_id=user.id),
            )
    else:
        partner_id = supplier_resident_presentation.partner_id_from_assignment(assignment)
        if partner_id is not None:
            residents.extend(
                await session_state.find_supplier_resident_sessions_by_partner_id(partner_id),
            )
    return residents


async def notify_supplier_resident_followup(
    *,
    resident: SessionSnapshot,
    assignment: dict[str, Any],
    action_payload: dict[str, Any],
    result: dict[str, Any],
    idempotency_key: str,
    content: str,
    trace_id: str,
    session_state: Any,
    publish: PublishEvent,
) -> None:
    state = dict(resident.state or {})
    event_at = datetime.now(timezone.utc).isoformat()
    order_session_summary: dict[str, Any] | None = None
    order_session_message_recorded = False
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
        order_session = None
    if order_session is not None:
        order_session_summary, order_session_message_recorded = await update_order_followup_session(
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

    current_messages = supplier_followup_notification_payloads.list_dicts(
        state.get("messages"),
    )
    already_recorded = supplier_followup_notification_payloads.has_followup_message(
        current_messages,
        idempotency_key,
    )
    message = supplier_followup_notification_payloads.followup_message_record(
        assignment_id=str(assignment.get("id") or ""),
        action_payload=action_payload,
        idempotency_key=idempotency_key,
        content=content,
        event_at=event_at,
    )
    projection = supplier_followup_notification_payloads.resident_followup_projection(
        state=state,
        assignment=assignment,
        message=message,
        already_recorded=already_recorded,
        order_session_summary=order_session_summary,
    )
    updated = await session_state.patch_state(
        str(resident.id),
        {
            "status": "supplier_resident_active",
            **role_state_payload("supplier"),
            **projection,
        },
    )
    if not already_recorded:
        await publish(
            "message.assistant.created",
            snapshot=updated,
            trace_id=trace_id,
            payload=message,
        )
    if order_session_summary is not None and order_session_message_recorded:
        await publish(
            "workflow.supplier.order_followup_session.updated",
            snapshot=updated,
            trace_id=trace_id,
            payload={
                "session": order_session_summary,
                "followupRequest": action_payload,
            },
        )
    if already_recorded:
        return
    await publish(
        "workflow.supplier.followup_requested",
        snapshot=updated,
        trace_id=trace_id,
        payload={
            "assignment": assignment,
            "request": action_payload,
            "result": result,
        },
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
