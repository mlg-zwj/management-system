from __future__ import annotations

from typing import Any
from uuid import uuid4

from backend.app.modules.procurement.handlers import approval_runtime
from backend.app.services.session_state import SessionSnapshot


def test_approval_runtime_maps_purchase_manager_profile() -> None:
    profile = approval_runtime.PURCHASE_MANAGER_APPROVAL_PROFILE

    assert approval_runtime.state_key(profile) == "purchase_manager_approval"
    assert approval_runtime.event_prefix(profile) == "workflow.procurement.purchase_approval"
    assert approval_runtime.status(profile, "listed") == "purchase_manager_approval_listed"


def test_approval_runtime_maps_design_profile_by_default() -> None:
    profile = approval_runtime.DESIGN_MANAGER_APPROVAL_PROFILE

    assert approval_runtime.state_key(profile) == "design_order_transfer"
    assert approval_runtime.event_prefix(profile) == "workflow.procurement.design_order_transfer"
    assert approval_runtime.status(profile, "detail") == "design_order_transfer_detail"


def test_approval_runtime_reads_state_dict_only() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="审批会话",
        state={
            "design_order_transfer": {"status": "listed"},
            "purchase_manager_approval": "invalid",
        },
    )

    assert approval_runtime.state(snapshot, approval_runtime.DESIGN_MANAGER_APPROVAL_PROFILE) == {
        "status": "listed"
    }
    assert (
        approval_runtime.state(
            snapshot,
            approval_runtime.PURCHASE_MANAGER_APPROVAL_PROFILE,
        )
        == {}
    )


def test_load_current_todos_uses_profile_query_runner(monkeypatch: Any) -> None:
    calls: list[dict[str, Any]] = []

    def fake_query(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {"rows": [{"requestId": 1}]}

    monkeypatch.setattr(approval_runtime, "query_runner", lambda profile: fake_query)

    result = approval_runtime.load_current_todos(
        approval_runtime.DESIGN_MANAGER_APPROVAL_PROFILE,
        "http://erp.local",
        "erp-token",
    )

    assert result == {"rows": [{"requestId": 1}]}
    assert calls == [
        {
            "base_url": "http://erp.local",
            "token": "erp-token",
            "query_type": "todo_list",
            "page_num": 1,
            "page_size": 10,
        }
    ]
