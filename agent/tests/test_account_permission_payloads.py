from __future__ import annotations

from backend.app.modules.account.adapters import permission_payloads


def test_account_permission_query_payload_accepts_camel_and_snake_aliases() -> None:
    payload = permission_payloads.query_payload(
        {
            "intent": "assign_user_roles",
            "target_user_id": 12,
            "role_ids": [2, 5],
            "question": "给用户12分配角色2和5",
        },
        "fallback question",
    )

    assert payload == {
        "intent": "assign_user_roles",
        "targetUserId": 12,
        "roleIds": [2, 5],
        "roleId": None,
        "menuIds": None,
        "question": "给用户12分配角色2和5",
    }


def test_account_permission_fallback_payload_is_diagnose_request() -> None:
    assert permission_payloads.fallback_query_payload("为什么不能看仓库") == {
        "intent": "diagnose",
        "question": "为什么不能看仓库",
    }


def test_account_permission_query_skill_kwargs_accepts_payload_aliases() -> None:
    kwargs = permission_payloads.query_skill_kwargs(
        {
            "intent": "update_role_menus",
            "role_id": 3,
            "menu_ids": [1, 2, 8],
        }
    )

    assert kwargs == {
        "intent": "update_role_menus",
        "target_user_id": None,
        "role_ids": None,
        "role_id": 3,
        "menu_ids": [1, 2, 8],
    }
