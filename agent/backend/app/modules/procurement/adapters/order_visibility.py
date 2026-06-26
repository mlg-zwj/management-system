"""Visibility filters for local procurement order projections."""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import Settings
from backend.app.db.models import ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import order_visibility_db

LOCAL_HIDDEN_ORDER_STATUSES = {
    "cancelled",
    "canceled",
    "deleted",
    "rejected",
    "closed",
    "quote_expired",
    "expired",
    "no_supplier_accepted",
}


def local_purchase_order_is_visible(order: ProcurementPurchaseOrder) -> bool:
    status = str(getattr(order, "status", "") or "").strip().lower()
    closed_reason = str(getattr(order, "closed_reason", "") or "").strip().lower()
    if status in LOCAL_HIDDEN_ORDER_STATUSES:
        return False
    if getattr(order, "closed_at", None) is not None and (
        status in LOCAL_HIDDEN_ORDER_STATUSES or closed_reason.startswith("erp_request_")
    ):
        return False
    return True


async def filter_visible_local_payloads(
    payloads: list[dict[str, Any]],
    settings: Settings,
) -> list[dict[str, Any]]:
    terminal_request_nos = await order_visibility_db.terminal_purchase_request_nos_from_database(
        payloads,
        settings,
    )
    if not terminal_request_nos:
        return payloads
    return [
        payload
        for payload in payloads
        if order_visibility_db.purchase_order_request_no(payload) not in terminal_request_nos
    ]
