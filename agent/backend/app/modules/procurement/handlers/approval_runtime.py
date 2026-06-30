"""采购/设计审批运行时映射。"""

from __future__ import annotations

from typing import Any

from backend.app.agent.skills import (
    read_procurement_approval_context,
    read_price_approval_context,
    read_purchase_approval_context,
    run_procurement_approval_action,
    run_procurement_approval_query,
    run_price_approval_action,
    run_price_approval_query,
    run_purchase_approval_action,
    run_purchase_approval_query,
)
from backend.app.modules.procurement.handlers import approval_conversation
from backend.app.services.session_state import SessionSnapshot

DESIGN_MANAGER_APPROVAL_PROFILE = approval_conversation.DESIGN_MANAGER_APPROVAL_PROFILE
PURCHASE_MANAGER_APPROVAL_PROFILE = approval_conversation.PURCHASE_MANAGER_APPROVAL_PROFILE
GENERAL_MANAGER_PRICE_APPROVAL_PROFILE = approval_conversation.GENERAL_MANAGER_PRICE_APPROVAL_PROFILE
DESIGN_ORDER_TRANSFER_STATE_KEY = "design_order_transfer"
PURCHASE_MANAGER_APPROVAL_STATE_KEY = "purchase_manager_approval"
GENERAL_MANAGER_PRICE_APPROVAL_STATE_KEY = "general_manager_price_approval"

CONTEXT_READERS = {
    DESIGN_MANAGER_APPROVAL_PROFILE: read_procurement_approval_context,
    PURCHASE_MANAGER_APPROVAL_PROFILE: read_purchase_approval_context,
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: read_price_approval_context,
}

QUERY_RUNNERS = {
    DESIGN_MANAGER_APPROVAL_PROFILE: run_procurement_approval_query,
    PURCHASE_MANAGER_APPROVAL_PROFILE: run_purchase_approval_query,
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: run_price_approval_query,
}

ACTION_RUNNERS = {
    DESIGN_MANAGER_APPROVAL_PROFILE: run_procurement_approval_action,
    PURCHASE_MANAGER_APPROVAL_PROFILE: run_purchase_approval_action,
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: run_price_approval_action,
}

STATE_KEYS = {
    DESIGN_MANAGER_APPROVAL_PROFILE: DESIGN_ORDER_TRANSFER_STATE_KEY,
    PURCHASE_MANAGER_APPROVAL_PROFILE: PURCHASE_MANAGER_APPROVAL_STATE_KEY,
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: GENERAL_MANAGER_PRICE_APPROVAL_STATE_KEY,
}

EVENT_PREFIXES = {
    DESIGN_MANAGER_APPROVAL_PROFILE: "workflow.procurement.design_order_transfer",
    PURCHASE_MANAGER_APPROVAL_PROFILE: "workflow.procurement.purchase_approval",
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: "workflow.procurement.price_approval",
}

STATUS_PREFIXES = {
    DESIGN_MANAGER_APPROVAL_PROFILE: "design_order_transfer",
    PURCHASE_MANAGER_APPROVAL_PROFILE: "purchase_manager_approval",
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE: "general_manager_price_approval",
}


def context_reader(profile: str):
    return CONTEXT_READERS.get(profile, read_procurement_approval_context)


def query_runner(profile: str):
    return QUERY_RUNNERS.get(profile, run_procurement_approval_query)


def action_runner(profile: str):
    return ACTION_RUNNERS.get(profile, run_procurement_approval_action)


def state_key(profile: str) -> str:
    return STATE_KEYS.get(profile, DESIGN_ORDER_TRANSFER_STATE_KEY)


def event_prefix(profile: str) -> str:
    return EVENT_PREFIXES.get(profile, "workflow.procurement.design_order_transfer")


def status(profile: str, phase: str) -> str:
    prefix = STATUS_PREFIXES.get(profile, "design_order_transfer")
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
