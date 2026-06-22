"""采购领域的侧边栏会话可见性扩展。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from backend.app.platform.sessions import sidebar as session_sidebar

_registered = False

_PURCHASE_ROLE_KEYS = {"purchase_user", "purchase_manager"}
_SUPPLIER_ORDER_SESSION_KINDS = {
    "buyer_supplier_order",
    "supplier_order_followup",
    "supplier_order_session",
}


def procurement_sidebar_conversation_kind(state: Mapping[str, Any]) -> str | None:
    session_kind = str(state.get("sessionKind") or "")
    return "supplier_order" if session_kind in _SUPPLIER_ORDER_SESSION_KINDS else None


def procurement_sidebar_session_visible(state: Mapping[str, Any], role_key: str) -> bool:
    session_kind = str(state.get("sessionKind") or "")
    session_role = session_sidebar.sidebar_role_key(state)
    normalized_session_role = str(session_role or "").strip().lower()
    if role_key == "supplier":
        return normalized_session_role == "supplier" or session_kind in _SUPPLIER_ORDER_SESSION_KINDS
    if role_key in _PURCHASE_ROLE_KEYS:
        return normalized_session_role in _PURCHASE_ROLE_KEYS or session_kind == "buyer_supplier_order"
    return False


def register_procurement_sidebar_session_visibility() -> None:
    global _registered
    if _registered:
        return
    session_sidebar.register_sidebar_conversation_kind_resolver(procurement_sidebar_conversation_kind)
    session_sidebar.register_sidebar_session_visibility_extension(procurement_sidebar_session_visible)
    _registered = True
