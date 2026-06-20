"""采购员常驻任务和统一任务投影。"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from backend.app.config.settings import Settings
from backend.app.events import StandardEvent
from backend.app.modules.procurement.adapters import buyer_resident_tasks
from backend.app.modules.procurement.adapters.buyer_intake_split_groups import (
    _default_split_groups,
)
from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _list_dicts,
    _positive_int,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_task_projection_payloads import (
    buyer_procurement_task_to_agent_task,
)
from backend.app.modules.procurement.core import BuyerFlowStatus
from backend.app.modules.procurement.handlers.trace_projection import record_buyer_task_projected_trace
from backend.app.platform.tasks.schemas import AgentTaskCreate
from backend.app.services.session_state import SessionSnapshot

UTC = timezone.utc
logger = logging.getLogger(__name__)


async def create_from_external_payload(
    *,
    session_state: Any,
    event_store: Any,
    agent_tasks: Any | None,
    buyer_user: Any,
    payload: dict[str, Any],
    normalized_payload: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    resident_owner = await session_state.ensure_role_resident_identity("purchase_user")
    resident = await session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
    request_key = str(normalized_payload.get("requestKey") or "")
    existing_task = buyer_resident_tasks.find_task_by_request_key(resident.state, request_key)
    existing_history = (
        None
        if existing_task
        else buyer_resident_tasks.find_task_history_by_request_key(
            resident.state,
            request_key,
        )
    )
    existing_record = existing_task or existing_history
    now = datetime.now(UTC).isoformat()
    task = {
        "id": str(existing_record.get("id") if existing_record else uuid4()),
        "status": str(existing_record.get("status") or BuyerFlowStatus.PENDING_SPLIT.value)
        if existing_record
        else BuyerFlowStatus.PENDING_SPLIT.value,
        "source": _str_or_none(normalized_payload.get("source"))
        or "erp_purchase_manager_approved",
        "requestKey": request_key or f"buyer-task:{uuid4()}",
        "externalRequestId": _str_or_none(normalized_payload.get("externalRequestId")),
        "externalOrderId": _str_or_none(normalized_payload.get("externalOrderId")),
        "orderNo": _str_or_none(normalized_payload.get("orderNo"))
        or _str_or_none(normalized_payload.get("requestNo"))
        or "待拆单采购任务",
        "requestNo": _str_or_none(normalized_payload.get("requestNo")),
        "orderType": _str_or_none(normalized_payload.get("orderType")) or "quote",
        "priceStatus": _str_or_none(normalized_payload.get("priceStatus")) or "requires_quote",
        "quoteTtlHours": _positive_int(
            normalized_payload.get("quoteTtlHours"),
            settings.procurement_default_quote_ttl_hours,
        ),
        "replyTimeoutMinutes": _positive_int(
            normalized_payload.get("replyTimeoutMinutes"),
            settings.procurement_default_acceptance_timeout_minutes,
        ),
        "details": _list_dicts(normalized_payload.get("details")),
        "candidateSuppliers": _list_dicts(normalized_payload.get("suppliers"))
        or _list_dicts(normalized_payload.get("candidateSuppliers")),
        "splitGroups": _default_split_groups(normalized_payload),
        "buyerUserId": str(buyer_user.id),
        "assignedBuyerUserId": str(buyer_user.id),
        "createdAt": _str_or_none(existing_record.get("createdAt")) if existing_record else now,
        "updatedAt": now,
        "erpPayload": payload,
    }
    if existing_record and existing_record.get("publishResult"):
        task["publishResult"] = existing_record.get("publishResult")
    if existing_record and existing_record.get("publishedAt"):
        task["publishedAt"] = existing_record.get("publishedAt")
    snapshot = await upsert_task_in_resident(
        session_state=session_state,
        event_store=event_store,
        session_id=resident.id,
        task=task,
        announce=existing_record is None,
    )
    await upsert_unified_task_projection(agent_tasks=agent_tasks, task=task)
    try:
        await record_buyer_task_projected_trace(task)
    except Exception:  # noqa: BLE001 - trace 投影不能阻断采购任务入队。
        logger.exception("procurement_trace_buyer_task_projection_failed")
    return {
        "task": task,
        "session": {
            "session_id": str(snapshot.id),
            "user_id": str(snapshot.user_id),
            "title": snapshot.title,
            "state": snapshot.state,
        },
    }


async def upsert_task_in_resident(
    *,
    session_state: Any,
    event_store: Any,
    session_id: str | UUID,
    task: dict[str, Any],
    announce: bool,
) -> Any:
    snapshot = await session_state.get_session(session_id)
    state = dict(snapshot.state)
    current_tasks = [
        item
        for item in state.get("buyer_procurement_tasks", [])
        if isinstance(item, dict)
        and item.get("id")
        and buyer_resident_tasks.is_open_resident_task(item)
    ]
    task_id = str(task.get("id"))
    next_tasks = [item for item in current_tasks if str(item.get("id")) != task_id]
    if buyer_resident_tasks.is_open_resident_task(task):
        next_tasks.insert(0, task)
    patch = {
        "status": "purchase_user_resident_active"
        if next_tasks
        else "purchase_user_resident_idle",
        "buyer_procurement_tasks": next_tasks[:40],
        "buyer_procurement_task_history": buyer_resident_tasks.upsert_task_history(
            state.get("buyer_procurement_task_history"),
            task,
        ),
    }
    updated = await session_state.patch_state(session_id, patch)
    await event_store.publish(
        StandardEvent(
            type="workflow.buyer.procurement_intake_received"
            if announce
            else "workflow.buyer.procurement_task_updated",
            layer="agent",
            session_id=str(session_id),
            payload={"task": task},
        )
    )
    return updated


async def upsert_unified_task_projection(
    *,
    agent_tasks: Any | None,
    task: dict[str, Any],
) -> None:
    if agent_tasks is None:
        return
    projection = buyer_procurement_task_to_agent_task(task)
    await agent_tasks.upsert_task_by_source(
        AgentTaskCreate(
            domain=projection.domain,
            task_type=projection.task_type,
            source_system=projection.source_system,
            source_biz_type=projection.source_biz_type,
            source_biz_id=projection.source_biz_id,
            role_key=projection.role_key,
            assignee_user_id=projection.assignee_user_id,
            assignee_partner_id=projection.assignee_partner_id,
            status=projection.status,
            priority=projection.priority,
            title=projection.title,
            summary=projection.summary,
            payload=projection.payload,
            correlation_id=projection.correlation_id,
            due_at=projection.due_at,
        )
    )


async def project_purchase_approval_to_buyer_task(
    *,
    approval: dict[str, Any],
    trace_id: str,
    create_from_external_payload: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    publish: Callable[..., Awaitable[Any]],
    buyer_task_payload_from_purchase_approval: Callable[
        [dict[str, Any], dict[str, Any], dict[str, Any]],
        dict[str, Any],
    ],
    json_snapshot: Callable[[Any], Any],
) -> dict[str, Any]:
    detail = approval.get("detail") if isinstance(approval.get("detail"), dict) else {}
    result = approval.get("result") if isinstance(approval.get("result"), dict) else {}
    task_payload = buyer_task_payload_from_purchase_approval(approval, detail, result)
    projection = await create_from_external_payload(task_payload)
    session = projection["session"]
    await publish(
        "workflow.buyer.procurement_intake_projected",
        snapshot=SessionSnapshot(
            id=UUID(str(session["session_id"])),
            user_id=UUID(str(session["user_id"])),
            title=session.get("title"),
            state=session.get("state") or {},
        ),
        trace_id=trace_id,
        payload={
            "approval": json_snapshot(
                {key: value for key, value in approval.items() if key != "detail"}
            ),
            "task": json_snapshot(projection.get("task")),
        },
    )
    return projection
