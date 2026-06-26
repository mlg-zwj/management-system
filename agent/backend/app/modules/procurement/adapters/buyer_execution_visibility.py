"""Visibility rules for buyer resident procurement execution state."""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters import order_visibility_db

BUYER_EXECUTION_STATE_KEYS = (
    "buyer_procurement_tasks",
    "buyer_procurement_task_history",
    "buyer_quote_notifications",
    "buyer_supplier_reply_notifications",
)


async def terminal_purchase_request_identities(
    *,
    state: dict[str, Any],
    purchase_orders: list[dict[str, Any]],
    settings: Settings | None = None,
) -> tuple[set[str], set[str]]:
    records = [
        *list_dicts(state.get("buyer_procurement_tasks")),
        *list_dicts(state.get("buyer_procurement_task_history")),
        *list_dicts(state.get("buyer_quote_notifications")),
        *list_dicts(state.get("buyer_supplier_reply_notifications")),
        *purchase_orders,
    ]
    return await order_visibility_db.terminal_purchase_request_identities_from_database(
        records,
        settings or get_settings(),
    )


def without_terminal_purchase_requests(
    state: dict[str, Any],
    terminal_nos: set[str],
    terminal_ids: set[str],
) -> dict[str, Any]:
    next_state = dict(state)
    for key in BUYER_EXECUTION_STATE_KEYS:
        value = next_state.get(key)
        if isinstance(value, list):
            next_state[key] = [
                item
                for item in value
                if not (
                    isinstance(item, dict)
                    and matches_terminal_purchase_request(item, terminal_nos, terminal_ids)
                )
            ]
    return next_state


def matches_terminal_purchase_request(
    record: dict[str, Any],
    terminal_nos: set[str],
    terminal_ids: set[str],
) -> bool:
    request_no = order_visibility_db.purchase_request_no(record)
    request_id = order_visibility_db.purchase_request_id(record)
    return bool(
        (request_no and request_no in terminal_nos)
        or (request_id and request_id in terminal_ids)
    )


def list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
