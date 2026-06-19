"""采购/设计审批运行时映射。"""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills import (
    read_procurement_approval_context,
    read_purchase_approval_context,
    run_procurement_approval_action,
    run_procurement_approval_query,
    run_purchase_approval_action,
    run_purchase_approval_query,
)
from backend.app.modules.procurement.handlers import approval_conversation
from backend.app.services.session_state import SessionSnapshot

DESIGN_MANAGER_APPROVAL_PROFILE = approval_conversation.DESIGN_MANAGER_APPROVAL_PROFILE
PURCHASE_MANAGER_APPROVAL_PROFILE = approval_conversation.PURCHASE_MANAGER_APPROVAL_PROFILE
DESIGN_ORDER_TRANSFER_STATE_KEY = "design_order_transfer"
PURCHASE_MANAGER_APPROVAL_STATE_KEY = "purchase_manager_approval"


def context_reader(profile: str):
    return (
        read_purchase_approval_context
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else read_procurement_approval_context
    )


def query_runner(profile: str):
    return (
        run_purchase_approval_query
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else run_procurement_approval_query
    )


def action_runner(profile: str):
    return (
        run_purchase_approval_action
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else run_procurement_approval_action
    )


def state_key(profile: str) -> str:
    return (
        PURCHASE_MANAGER_APPROVAL_STATE_KEY
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else DESIGN_ORDER_TRANSFER_STATE_KEY
    )


def event_prefix(profile: str) -> str:
    return (
        "workflow.procurement.purchase_approval"
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else "workflow.procurement.design_order_transfer"
    )


def status(profile: str, phase: str) -> str:
    prefix = (
        "purchase_manager_approval"
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else "design_order_transfer"
    )
    return f"{prefix}_{phase}"


def state(snapshot: SessionSnapshot, profile: str) -> dict[str, Any]:
    value = snapshot.state.get(state_key(profile))
    return value if isinstance(value, dict) else {}


def load_current_todos(profile: str, base_url: str, token: str) -> dict[str, Any]:
    return query_runner(profile)(
        base_url=base_url,
        token=token,
        query_type="todo_list",
        page_num=1,
        page_size=10,
    )
