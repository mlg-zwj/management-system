"""仓库到货提醒事件处理。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from backend.app.events import StandardEvent
from backend.app.modules.procurement.adapters.warehouse_arrival_notification_payloads import (
    warehouse_arrival_message,
    warehouse_arrival_notification,
)
from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent


async def handle_supplier_shipment_recorded(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    assignment = event.payload.get("assignment")
    shipment_payload = event.payload.get("shipment")
    erp_result = event.payload.get("erpResult")
    if not isinstance(assignment, dict):
        return
    await notify_warehouse_arrival_pending(
        session_state=context.session_state,
        event_store=context.event_store,
        assignment=assignment,
        shipment_payload=shipment_payload if isinstance(shipment_payload, dict) else {},
        erp_result=erp_result if isinstance(erp_result, dict) else {},
    )


async def notify_warehouse_arrival_pending(
    *,
    session_state: Any,
    event_store: Any,
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> None:
    if session_state is None or event_store is None:
        return
    notification = warehouse_arrival_notification(assignment, shipment_payload, erp_result)
    role_owner = await session_state.ensure_role_resident_identity("warehouse_user")
    resident = await session_state.ensure_role_resident_session(
        role_key="warehouse_user",
        user_id=role_owner.id,
        title="仓库人员常驻会话",
        welcome="这里是仓库人员常驻会话。供应商发货、到货确认和入库异常会集中推送到这里。",
        extra_state={
            "roleResidentLabel": "仓库人员",
            "roleResidentTitle": "仓库人员常驻会话",
            "warehouse_arrival_notifications": [],
        },
    )
    state = dict(resident.state)
    current_notifications = [
        item
        for item in state.get("warehouse_arrival_notifications", [])
        if isinstance(item, dict)
    ]
    notification_id = str(notification["id"])
    next_notifications = [
        item for item in current_notifications if str(item.get("id")) != notification_id
    ]
    next_notifications.insert(0, notification)

    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": warehouse_arrival_message(notification),
        "warehouseArrivalNotificationId": notification_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    messages.append(message)
    await session_state.patch_state(
        resident.id,
        {
            "status": "warehouse_user_resident_active",
            "warehouse_arrival_notifications": next_notifications[:80],
            "messages": messages[-100:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="agent",
            session_id=str(resident.id),
            payload=message,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="workflow.warehouse.arrival_pending",
            layer="agent",
            session_id=str(resident.id),
            payload={"notification": notification},
        )
    )
