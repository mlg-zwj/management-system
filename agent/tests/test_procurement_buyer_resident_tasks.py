from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_resident_tasks import (
    find_task,
    find_task_by_request_key,
    find_task_history_by_request_key,
    is_open_resident_task,
    upsert_task_history,
)
from backend.app.modules.procurement.core import BuyerFlowStatus


def test_find_task_prefers_active_resident_tasks() -> None:
    state = {
        "buyer_procurement_tasks": [
            {"id": "task-1", "requestKey": "REQ-1", "status": "pending_split"},
        ],
        "buyer_procurement_task_history": [
            {"id": "old-task", "requestKey": "REQ-1", "status": "completed"},
        ],
    }

    assert find_task(state, "task-1") == state["buyer_procurement_tasks"][0]
    assert find_task_by_request_key(state, "REQ-1") == state["buyer_procurement_tasks"][0]
    assert (
        find_task_history_by_request_key(state, "REQ-1")
        == state["buyer_procurement_task_history"][0]
    )


def test_open_resident_task_follows_buyer_flow_visibility() -> None:
    assert is_open_resident_task({"status": "pending_split", "requestKey": "REQ-1"})
    assert not is_open_resident_task({"status": "completed", "requestKey": "REQ-1"})


def test_upsert_task_history_keeps_latest_snapshot_and_default_status() -> None:
    history = upsert_task_history(
        [
            {"id": "task-1", "requestKey": "REQ-OLD", "status": "pending_order"},
            {"id": "task-2", "requestKey": "REQ-2", "status": "pending_order"},
        ],
        {"id": "task-1", "requestKey": "REQ-1", "requestNo": "PR-1"},
    )

    assert history[0] == {
        "id": "task-1",
        "requestKey": "REQ-1",
        "requestNo": "PR-1",
        "orderNo": None,
        "status": BuyerFlowStatus.PENDING_SPLIT.value,
        "createdAt": None,
        "updatedAt": None,
        "publishedAt": None,
        "publishResult": None,
    }
    assert [item["id"] for item in history] == ["task-1", "task-2"]
