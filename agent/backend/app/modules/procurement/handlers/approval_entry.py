"""采购/设计审批入口 facade。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from backend.app.agent.role_profiles import role_capability
from backend.app.auth_db.session import auth_session_factory
from backend.app.db.session import async_session_factory
from backend.app.modules.procurement.handlers import (
    approval_conversation,
    buyer_task_projection,
    external_order_workflow,
)
from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
)
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient

DESIGN_MANAGER_APPROVAL_PROFILE = approval_conversation.DESIGN_MANAGER_APPROVAL_PROFILE
PURCHASE_MANAGER_APPROVAL_PROFILE = approval_conversation.PURCHASE_MANAGER_APPROVAL_PROFILE
PURCHASE_MANAGER_RESIDENT_TITLE = "采购主管的AI对话"
PURCHASE_MANAGER_PAGE_TITLE = "采购主管AI对话"


@dataclass(slots=True)
class ApprovalEntryDependencies:
    active_role_profile: Callable[[SessionSnapshot], Any]
    approval_conversation_dependencies: Callable[
        [],
        approval_conversation.ApprovalConversationDependencies,
    ]


def approval_profile_for_snapshot(
    snapshot: SessionSnapshot,
    *,
    active_profile: Any,
) -> str:
    approval_profile = role_capability(active_profile, "approvalProfile")
    if approval_profile == "purchase_manager":
        return PURCHASE_MANAGER_APPROVAL_PROFILE
    if approval_profile == "design_manager":
        return DESIGN_MANAGER_APPROVAL_PROFILE
    role_key = str(
        snapshot.state.get("roleResidentKey")
        or snapshot.state.get("roleContextKey")
        or snapshot.state.get("agent_profile")
        or ""
    )
    title = str(snapshot.title or "")
    if role_key == "purchase_manager" or title in {
        PURCHASE_MANAGER_RESIDENT_TITLE,
        PURCHASE_MANAGER_PAGE_TITLE,
    }:
        return PURCHASE_MANAGER_APPROVAL_PROFILE
    return DESIGN_MANAGER_APPROVAL_PROFILE


async def bootstrap_procurement_approval(
    *,
    snapshot: SessionSnapshot,
    trace_id: str | None,
    bearer_token: str | None,
    settings: Any,
    deps: ApprovalEntryDependencies,
) -> Any:
    profile = approval_profile_for_snapshot(
        snapshot,
        active_profile=deps.active_role_profile(snapshot),
    )
    return await approval_conversation.bootstrap_approval_flow(
        snapshot=snapshot,
        trace_id=trace_id,
        bearer_token=bearer_token,
        profile=profile,
        settings=settings,
        deps=deps.approval_conversation_dependencies(),
    )


async def open_procurement_approval_detail(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    settings: Any,
    deps: ApprovalEntryDependencies,
) -> Any:
    profile = approval_profile_for_snapshot(
        snapshot,
        active_profile=deps.active_role_profile(snapshot),
    )
    return await approval_conversation.open_approval_detail(
        snapshot=snapshot,
        payload=payload,
        trace_id=trace_id,
        bearer_token=bearer_token,
        profile=profile,
        settings=settings,
        deps=deps.approval_conversation_dependencies(),
    )


async def submit_procurement_approval_action(
    *,
    snapshot: SessionSnapshot,
    payload: dict[str, Any],
    trace_id: str | None,
    bearer_token: str | None,
    settings: Any,
    deps: ApprovalEntryDependencies,
) -> Any:
    profile = approval_profile_for_snapshot(
        snapshot,
        active_profile=deps.active_role_profile(snapshot),
    )
    return await approval_conversation.submit_approval_action(
        snapshot=snapshot,
        payload=payload,
        trace_id=trace_id,
        bearer_token=bearer_token,
        profile=profile,
        settings=settings,
        deps=deps.approval_conversation_dependencies(),
    )


async def project_purchase_approval_to_buyer_task(
    *,
    approval: dict[str, Any],
    trace_id: str,
    session_state: Any,
    event_store: Any,
    publish: Callable[..., Awaitable[None]],
    buyer_task_payload_from_purchase_approval: Callable[
        [dict[str, Any], dict[str, Any], dict[str, Any]],
        dict[str, Any],
    ],
    json_snapshot: Callable[[Any], Any],
) -> dict[str, Any]:
    external_orders = external_order_workflow.ExternalOrderWorkflow(async_session_factory)
    workflow = BuyerProcurementTaskWorkflow(
        async_session_factory,
        auth_session_factory,
        session_state=session_state,
        event_store=event_store,
        create_procurement_order=external_orders.create_external_procurement_order,
        agent_tasks=AgentTaskService(async_session_factory),
    )
    return await buyer_task_projection.project_purchase_approval_to_buyer_task(
        approval=approval,
        trace_id=trace_id,
        create_from_external_payload=workflow.create_from_external_payload,
        publish=publish,
        buyer_task_payload_from_purchase_approval=(
            buyer_task_payload_from_purchase_approval
        ),
        json_snapshot=json_snapshot,
    )


async def load_purchase_split_detail(
    *,
    base_url: str,
    token: str,
    request_id: int | None,
) -> dict[str, Any] | None:
    if request_id is None or not base_url or not token:
        return None
    try:
        client = ProcurementApiClient(base_url=base_url, token=token)
        return await asyncio.to_thread(client.get_split_detail, request_id)
    except Exception:
        return None
