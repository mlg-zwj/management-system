from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from backend.app.modules.procurement.handlers import design_import_transitions
from backend.app.services.session_state import SessionSnapshot


def run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


class FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot
        self.patches: list[tuple[str, dict[str, Any]]] = []

    async def patch_state(self, session_id: str, patch: dict[str, Any]) -> SessionSnapshot:
        self.patches.append((session_id, patch))
        self.snapshot.state = {**self.snapshot.state, **patch}
        return self.snapshot

    async def get_session(self, session_id: str) -> SessionSnapshot:
        assert session_id == str(self.snapshot.id)
        return self.snapshot


def snapshot_with_state(state: dict[str, Any] | None = None) -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购设计导入",
        state=state or {"status": "created"},
    )


def test_design_import_parsed_transition_patches_state_and_publishes_event() -> None:
    snapshot = snapshot_with_state()
    session_state = FakeSessionState(snapshot)
    published: list[dict[str, Any]] = []

    async def publish(event: str, **kwargs: Any) -> None:
        published.append({"event": event, **kwargs})

    state = {"fileName": "M250238-P4.xlsx", "canImport": True}
    fresh_snapshot = run(
        design_import_transitions.record_design_import_parsed(
            session_state=session_state,
            publish=publish,
            snapshot=snapshot,
            trace_id="trace-1",
            state=state,
        )
    )

    assert fresh_snapshot.state["status"] == "procurement_design_import_parsed"
    assert session_state.patches == [
        (
            str(snapshot.id),
            {
                "status": "procurement_design_import_parsed",
                "procurement_design_import": state,
            },
        )
    ]
    assert published == [
        {
            "event": "workflow.procurement.design_import_parsed",
            "snapshot": fresh_snapshot,
            "trace_id": "trace-1",
            "payload": state,
        }
    ]


def test_mold_repair_transition_uses_mold_repair_state_key() -> None:
    snapshot = snapshot_with_state()
    session_state = FakeSessionState(snapshot)
    published: list[dict[str, Any]] = []

    async def publish(event: str, **kwargs: Any) -> None:
        published.append({"event": event, **kwargs})

    state = {"fileName": "repair.dxf", "reportId": 7}
    fresh_snapshot = run(
        design_import_transitions.record_mold_repair_reported(
            session_state=session_state,
            publish=publish,
            snapshot=snapshot,
            trace_id="trace-2",
            state=state,
        )
    )

    assert fresh_snapshot.state["status"] == "procurement_design_mold_repair_reported"
    assert session_state.patches[0][1] == {
        "status": "procurement_design_mold_repair_reported",
        "procurement_design_mold_repair": state,
    }
    assert published[0]["event"] == "workflow.procurement.design_mold_repair_reported"
    assert published[0]["payload"] == state


def test_cancelled_transition_does_not_publish_event() -> None:
    snapshot = snapshot_with_state({"status": "procurement_design_import_parsed"})
    session_state = FakeSessionState(snapshot)
    state = {"fileName": "M250238-P4.xlsx", "importStatus": "cancelled"}

    fresh_snapshot = run(
        design_import_transitions.record_design_import_cancelled(
            session_state=session_state,
            snapshot=snapshot,
            state=state,
        )
    )

    assert fresh_snapshot.state["status"] == "procurement_design_import_parsed"
    assert session_state.patches == [
        (str(snapshot.id), {"procurement_design_import": state})
    ]


def test_imported_transition_patches_state_and_publishes_event() -> None:
    snapshot = snapshot_with_state({"status": "procurement_design_import_parsed"})
    session_state = FakeSessionState(snapshot)
    published: list[dict[str, Any]] = []

    async def publish(event: str, **kwargs: Any) -> None:
        published.append({"event": event, **kwargs})

    state = {"fileName": "M250238-P4.xlsx", "importStatus": "imported"}
    fresh_snapshot = run(
        design_import_transitions.record_design_imported(
            session_state=session_state,
            publish=publish,
            snapshot=snapshot,
            trace_id="trace-3",
            state=state,
        )
    )

    assert fresh_snapshot.state["status"] == "procurement_design_imported"
    assert session_state.patches[0][1] == {
        "status": "procurement_design_imported",
        "procurement_design_import": state,
    }
    assert published[0]["event"] == "workflow.procurement.design_imported"
    assert published[0]["payload"] == state
