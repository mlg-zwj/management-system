from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from backend.app.platform.sessions.sidebar import (
    sidebar_session_visible_for_role,
    sidebar_summary_payload,
)


UTC = timezone.utc


def _snapshot(
    *,
    state: dict[str, object],
    title: str = "测试会话",
) -> SimpleNamespace:
    now = datetime(2026, 6, 19, 12, 0, tzinfo=UTC)
    return SimpleNamespace(
        id=uuid4(),
        title=title,
        state=state,
        created_at=now,
        updated_at=now,
    )


def test_sidebar_summary_maps_resident_session_to_todo() -> None:
    snapshot = _snapshot(
        state={
            "sessionKind": "purchase_user_resident",
            "roleResidentKey": "purchase_user",
            "hasUnread": True,
        },
        title="采购人员常驻会话",
    )

    payload = sidebar_summary_payload(snapshot)

    assert payload["title"] == "采购人员常驻会话"
    assert payload["conversationKind"] == "todo"
    assert payload["roleResidentKey"] == "purchase_user"
    assert payload["hasUnread"] is True


def test_sidebar_visibility_keeps_supplier_order_sessions_for_supplier() -> None:
    snapshot = _snapshot(state={"sessionKind": "supplier_order_session"})

    assert sidebar_session_visible_for_role(snapshot, "supplier")
    assert not sidebar_session_visible_for_role(snapshot, "warehouse")


def test_sidebar_visibility_shares_buyer_supplier_order_with_purchase_roles() -> None:
    snapshot = _snapshot(state={"sessionKind": "buyer_supplier_order"})

    assert sidebar_session_visible_for_role(snapshot, "purchase_user")
    assert sidebar_session_visible_for_role(snapshot, "purchase_manager")
    assert sidebar_session_visible_for_role(snapshot, "purchase_staff")
    assert sidebar_session_visible_for_role(snapshot, "entrust_purchase_user")


def test_sidebar_visibility_normalizes_purchase_role_aliases() -> None:
    snapshot = _snapshot(
        state={
            "sessionKind": "chat",
            "roleResidentKey": "entrust_purchase_user",
            "unread": True,
        }
    )

    assert sidebar_session_visible_for_role(snapshot, "purchase_user")
    assert sidebar_session_visible_for_role(snapshot, "purchase_staff")
    assert sidebar_summary_payload(snapshot)["hasUnread"] is True
