from __future__ import annotations

from typing import Any

from backend.app.agent.skills.account_permission_query import run_account_permission_query_skill
from backend.app.workflow.procurement.client import ProcurementApiClient


def test_account_permission_diagnose_reads_context_without_writes(monkeypatch: Any) -> None:
    writes: list[Any] = []

    def fake_context(self: ProcurementApiClient) -> dict[str, Any]:
        del self
        return {
            "user": {"userId": 9, "userName": "admin", "admin": True},
            "roles": ["admin"],
            "permissions": ["*:*:*"],
        }

    monkeypatch.setattr(ProcurementApiClient, "current_user_context", fake_context)
    monkeypatch.setattr(ProcurementApiClient, "update_user_auth_roles", lambda *args, **kwargs: writes.append(args))
    monkeypatch.setattr(ProcurementApiClient, "update_system_role", lambda *args, **kwargs: writes.append(args))

    result = run_account_permission_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="为什么不能查仓库",
        intent="diagnose",
    )

    assert result["status"] == "ok"
    assert result["diagnostics"]["canAssignUserRoles"] is True
    assert writes == []


def test_account_permission_role_assignment_returns_confirmation_preview(monkeypatch: Any) -> None:
    def fake_context(self: ProcurementApiClient) -> dict[str, Any]:
        del self
        return {
            "user": {"userId": 1, "userName": "admin", "admin": True},
            "roles": ["admin"],
            "permissions": ["*:*:*"],
        }

    def fake_auth_roles(self: ProcurementApiClient, user_id: int) -> dict[str, Any]:
        del self
        assert user_id == 12
        return {"roles": [{"roleId": 2, "flag": True}, {"roleId": 5, "flag": False}]}

    monkeypatch.setattr(ProcurementApiClient, "current_user_context", fake_context)
    monkeypatch.setattr(ProcurementApiClient, "get_user_auth_roles", fake_auth_roles)

    result = run_account_permission_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="给用户12分配角色2和5",
        intent="assign_user_roles",
        target_user_id=12,
        role_ids=[2, 5],
    )

    assert result["status"] == "pending_confirmation"
    assert result["pendingChange"]["operation"] == "assign_user_roles"
    assert result["pendingChange"]["beforeRoleIds"] == [2]
    assert result["pendingChange"]["afterRoleIds"] == [2, 5]
