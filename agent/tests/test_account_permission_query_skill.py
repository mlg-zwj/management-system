from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.agent.skills.account_permission_query import run_account_permission_query_skill
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient


class _FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot

    async def get_session(self, _session_id: str) -> SessionSnapshot:
        return self.snapshot

    async def patch_state(self, _session_id: str, patch: dict[str, Any]) -> None:
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )


class _FakeEventBus:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> Any:
        self.events.append(event)
        return event


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _snapshot(pending: dict[str, Any] | None = None) -> SessionSnapshot:
    state: dict[str, Any] = {"status": "created", "messages": []}
    if pending is not None:
        state["account_permission_query_context"] = {"pendingChange": pending}
    return SessionSnapshot(id=uuid4(), user_id=uuid4(), title="账户权限诊断", state=state)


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


def test_account_permission_apply_uses_pending_change_and_clears_state(monkeypatch: Any) -> None:
    pending = {
        "changeId": "abc123",
        "operation": "assign_user_roles",
        "targetUserId": 12,
        "beforeRoleIds": [2],
        "afterRoleIds": [2, 5],
    }
    snapshot = _snapshot(pending)
    service = AgentService(_FakeSessionState(snapshot), _FakeEventBus())
    called: dict[str, Any] = {}

    def fake_apply(**kwargs: Any) -> dict[str, Any]:
        called.update(kwargs)
        return {"status": "ok", "operation": "assign_user_roles", "message": "done", "errors": []}

    monkeypatch.setattr("backend.app.agent.service.apply_account_permission_change", fake_apply)

    response = _run(
        service.submit_account_permission_apply(
            snapshot=snapshot,
            payload={"changeId": "abc123", "accepted": True},
            bearer_token="erp-token",
        )
    )

    assert response.decision == "account.permission.apply.ok"
    assert called["pending_change"]["targetUserId"] == 12
    assert service.session_state.snapshot.state["account_permission_query_context"].get("pendingChange") is None
