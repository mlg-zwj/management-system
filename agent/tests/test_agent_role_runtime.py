from __future__ import annotations

import asyncio
from uuid import uuid4

from backend.app.agent import role_runtime
from backend.app.agent.role_profiles import role_profile_for_key
from backend.app.services.session_state import SessionSnapshot


class _FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot
        self.patches: list[dict] = []

    async def patch_state(self, session_id: str, patch: dict) -> None:
        self.session_id = session_id
        self.patches.append(patch)
        return None

    async def get_session(self, session_id: str) -> SessionSnapshot:
        assert session_id == self.session_id
        state = dict(self.snapshot.state)
        for patch in self.patches:
            state.update(patch)
        return SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state=state,
        )


def _snapshot(*, title: str | None = None, state: dict | None = None) -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title=title,
        state=state or {},
    )


def test_ensure_explicit_active_role_infers_production_planner_from_context() -> None:
    snapshot = _snapshot(title="排产人员常驻会话")
    session_state = _FakeSessionState(snapshot)

    updated = asyncio.run(
        role_runtime.ensure_explicit_active_role(
            session_state,
            snapshot,
            None,
        )
    )

    assert session_state.patches[0]["activeRole"]["key"] == "production_planner"
    assert session_state.patches[0]["roleContextKey"] == "production_planner"
    assert updated.state["roleContextLabel"] == "排产人员"


def test_role_skill_denied_message_lists_role_scope() -> None:
    profile = role_profile_for_key("supplier")

    message = role_runtime.role_skill_denied_message(
        profile,
        "procurement_action.dispatch_quote",
    )

    assert "当前 activeRole 是 供应商" in message
    assert "procurement_action.dispatch_quote" in message
    assert "supplier_reply" in message


def test_can_use_warehouse_query_uses_active_role_capability() -> None:
    snapshot = _snapshot(state={})
    profile = role_profile_for_key("purchase_user")

    assert (
        role_runtime.can_use_warehouse_query(
            snapshot,
            "unknown",
            active_role_profile=profile,
        )
        is True
    )


def test_can_use_warehouse_query_rejects_warehouse_actor_alias() -> None:
    snapshot = _snapshot(
        state={
            "roleResidentKey": "",
            "roleResidentLabel": "",
        }
    )

    assert role_runtime.can_use_warehouse_query(snapshot, "entrust_warehouse_user") is False


def test_can_use_warehouse_query_rejects_unscoped_role() -> None:
    snapshot = _snapshot(
        state={
            "roleResidentKey": "supplier",
            "roleResidentLabel": "供应商",
        }
    )
    profile = role_profile_for_key("supplier")

    assert (
        role_runtime.can_use_warehouse_query(
            snapshot,
            "supplier",
            active_role_profile=profile,
        )
        is False
    )


def test_can_run_scheduling_action_uses_role_capability() -> None:
    profile = role_profile_for_key("production_planner")

    assert role_runtime.can_run_scheduling_action(profile) is True


def test_can_run_scheduling_action_rejects_other_roles() -> None:
    profile = role_profile_for_key("purchase_user")

    assert role_runtime.can_run_scheduling_action(profile) is False
    assert role_runtime.can_run_scheduling_action(None) is False


def test_system_prompt_uses_scheduling_prompt_for_production_planner() -> None:
    snapshot = _snapshot(
        title="排产窗口",
        state={"activeRole": {"key": "production_planner"}},
    )

    prompt = role_runtime.system_prompt(snapshot)

    assert "排产人员 AI 对话助手" in prompt
    assert "当前 activeRole：production_planner" in prompt
