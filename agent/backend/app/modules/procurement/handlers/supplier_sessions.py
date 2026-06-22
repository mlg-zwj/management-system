"""供应商驻留会话事件处理。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from backend.app.agent.role_proactive_messages import append_role_proactive_message
from backend.app.events import StandardEvent
from backend.app.modules.procurement.adapters import (
    supplier_resident_messages,
    supplier_resident_targets,
)
from backend.app.modules.procurement.adapters.supplier_shipment_notification_payloads import (
    supplier_shipment_message,
)
from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent


async def handle_order_published(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await notify_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        actor=event.actor,
    )


async def handle_supplier_order_changed(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    if not isinstance(assignment, dict):
        return
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_resident_messages.supplier_reply_message(assignment),
        actor=event.actor,
    )


async def handle_supplier_exception_reported(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    exception = event.payload.get("exception")
    if not isinstance(assignment, dict):
        return
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_resident_messages.supplier_exception_message(
            assignment,
            exception if isinstance(exception, dict) else {},
        ),
        actor=event.actor,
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
    await sync_supplier_resident_order(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        message=supplier_shipment_message(
            assignment,
            shipment if isinstance(shipment, dict) else {},
            erp_result if isinstance(erp_result, dict) else {},
        ),
        actor=event.actor,
    )


async def notify_supplier_resident_orders(
    *,
    session_state: Any,
    event_store: Any,
    assignments: Any,
) -> None:
    if not isinstance(assignments, list):
        return
    for assignment in [item for item in assignments if isinstance(item, dict)]:
        await notify_supplier_resident_order(
            session_state=session_state,
            event_store=event_store,
            assignment=assignment,
        )


async def notify_supplier_resident_order(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    actor: dict[str, Any] | None = None,
) -> None:
    if session_state is None or event_store is None or assignment.get("status") != "published":
        return
    residents = await supplier_resident_targets.supplier_resident_sessions(
        session_state=session_state,
        assignment=assignment,
        actor=actor or {},
    )
    if not residents:
        return

    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        state = dict(resident.state)
        current_orders = [
            item for item in state.get("supplier_orders", []) if isinstance(item, dict)
        ]
        assignment_id = str(assignment.get("id"))
        next_orders = [item for item in current_orders if str(item.get("id")) != assignment_id]
        next_orders.insert(0, assignment)

        updated = await append_role_proactive_message(
            session_state=session_state,
            event_store=event_store,
            snapshot=resident,
            role_key="supplier",
            topic=supplier_resident_messages.supplier_assignment_topic(assignment),
            content=supplier_resident_messages.supplier_received_message(assignment),
            payload={"assignment": assignment},
            state_patch={
                "status": "supplier_resident_active",
                "supplier_orders": next_orders[:50],
            },
        )
        await event_store.publish(
            StandardEvent(
                type="workflow.supplier.order_received",
                layer="agent",
                session_id=str(updated.id),
                payload={"assignment": assignment},
            )
        )


async def sync_supplier_resident_order(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    message: str,
    actor: dict[str, Any] | None = None,
) -> None:
    if session_state is None:
        return
    residents = await supplier_resident_targets.supplier_resident_sessions(
        session_state=session_state,
        assignment=assignment,
        actor=actor or {},
    )
    if not residents:
        return

    seen_session_ids: set[str] = set()
    for resident in residents:
        if str(resident.id) in seen_session_ids:
            continue
        seen_session_ids.add(str(resident.id))
        state = dict(resident.state)
        current_orders = [
            item for item in state.get("supplier_orders", []) if isinstance(item, dict)
        ]
        assignment_id = str(assignment.get("id"))
        next_orders = []
        replaced = False
        for item in current_orders:
            if str(item.get("id")) == assignment_id:
                next_orders.append(assignment)
                replaced = True
            else:
                next_orders.append(item)
        if not replaced:
            next_orders.insert(0, assignment)

        messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
        next_message = {
            "id": str(uuid4()),
            "role": "assistant",
            "content": message,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        messages.append(next_message)
        await session_state.patch_state(
            resident.id,
            {
                "status": "supplier_resident_active",
                "supplier_orders": next_orders[:50],
                "messages": messages[-80:],
            },
        )
        if event_store is not None:
            await event_store.publish(
                StandardEvent(
                    type="message.assistant.created",
                    layer="agent",
                    session_id=str(resident.id),
                    payload=next_message,
                )
            )
