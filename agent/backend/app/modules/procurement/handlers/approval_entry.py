"""采购/设计审批入口 facade。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from backend.app.agent.role_profiles import role_capability
from backend.app.modules.procurement.handlers import approval_conversation
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient

DESIGN_MANAGER_APPROVAL_PROFILE = approval_conversation.DESIGN_MANAGER_APPROVAL_PROFILE
PURCHASE_MANAGER_APPROVAL_PROFILE = approval_conversation.PURCHASE_MANAGER_APPROVAL_PROFILE
GENERAL_MANAGER_PRICE_APPROVAL_PROFILE = approval_conversation.GENERAL_MANAGER_PRICE_APPROVAL_PROFILE
PURCHASE_MANAGER_RESIDENT_TITLE = "采购主管的AI对话"
PURCHASE_MANAGER_PAGE_TITLE = "采购主管AI对话"
GENERAL_MANAGER_RESIDENT_TITLE = "总经理常驻会话"
GENERAL_MANAGER_PAGE_TITLE = "总经理AI对话"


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
    if approval_profile == "general_manager_price":
        return GENERAL_MANAGER_PRICE_APPROVAL_PROFILE
    role_key = str(
        snapshot.state.get("roleResidentKey")
        or snapshot.state.get("roleContextKey")
        or ""
    )
    title = str(snapshot.title or "")
    if role_key == "purchase_manager" or title in {
        PURCHASE_MANAGER_RESIDENT_TITLE,
        PURCHASE_MANAGER_PAGE_TITLE,
    }:
        return PURCHASE_MANAGER_APPROVAL_PROFILE
    if role_key == "general_manager" or title in {
        GENERAL_MANAGER_RESIDENT_TITLE,
        GENERAL_MANAGER_PAGE_TITLE,
    }:
        return GENERAL_MANAGER_PRICE_APPROVAL_PROFILE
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
