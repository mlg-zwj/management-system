from __future__ import annotations

from backend.app.modules.account.adapters import permission_apply


def test_account_permission_apply_change_id_accepts_aliases() -> None:
    assert permission_apply.change_id({"changeId": "abc"}) == "abc"
    assert permission_apply.change_id({"change_id": "xyz"}) == "xyz"


def test_account_permission_apply_pending_match_requires_same_change() -> None:
    assert permission_apply.pending_matches("abc", {"changeId": "abc"}) is True
    assert permission_apply.pending_matches("", {"changeId": "abc"}) is False
    assert permission_apply.pending_matches("abc", {"changeId": "def"}) is False


def test_account_permission_apply_cancel_and_accept_rules() -> None:
    assert permission_apply.is_cancelled({"accepted": False}) is True
    assert permission_apply.is_cancelled({"action": "cancel"}) is True
    assert permission_apply.is_cancelled({"accepted": True}) is False
    assert permission_apply.is_accepted({"accepted": True}) is True
    assert permission_apply.is_accepted({"accepted": "true"}) is False
