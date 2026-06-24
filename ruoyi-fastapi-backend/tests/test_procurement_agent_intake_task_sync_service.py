from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any

import pytest

sys.argv = [sys.argv[0]]

from module_admin.service import procurement_agent_intake_task_sync_service as sync_module
from module_admin.service.procurement_agent_intake_task_sync_service import (
    ProcurementAgentIntakeTaskSyncService,
)


@dataclass
class _Request:
    id: int = 1
    request_no: str = "PR-ACTIVE"
    is_deleted: int = 0
    status: int = 1
    approval_status: str | None = "approved"
    current_stage_code: str | None = "approved"


class _Response:
    def __init__(self, payload: dict[str, Any] | None = None, status_code: int = 200) -> None:
        self._payload = payload or {}
        self.status_code = status_code

    def json(self) -> dict[str, Any]:
        return self._payload

    def raise_for_status(self) -> None:
        return None


class _Client:
    get_payload: dict[str, Any] = {"tasks": []}
    posts: list[dict[str, Any]] = []

    def __init__(self, **_kwargs: Any) -> None:
        return None

    async def __aenter__(self) -> "_Client":
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

    async def get(self, url: str, **kwargs: Any) -> _Response:
        return _Response({"url": url, **self.get_payload, "headers": kwargs.get("headers")})

    async def post(self, url: str, **kwargs: Any) -> _Response:
        self.posts.append({"url": url, **kwargs})
        return _Response(status_code=202)


def test_request_no_from_task_rejects_po_numbers_and_accepts_pr_keys() -> None:
    service = ProcurementAgentIntakeTaskSyncService

    assert service._request_no_from_task({"requestNo": "PO20260624001"}) is None
    assert service._request_no_from_task({"orderNo": "PO20260624001"}) is None
    assert service._request_no_from_task({"orderNo": "PR20260624083330"}) == "PR20260624083330"
    assert (
        service._request_no_from_task({"requestKey": "purchase-approved:PR20260624083330"})
        == "PR20260624083330"
    )
    assert service._request_no_from_task({"requestKey": "purchase-approved:PO20260624001"}) is None


def test_should_delete_agent_task_for_missing_or_terminal_purchase_request() -> None:
    service = ProcurementAgentIntakeTaskSyncService

    assert service._should_delete_agent_task(None) is True
    assert service._should_delete_agent_task(_Request(is_deleted=1)) is True
    assert service._should_delete_agent_task(_Request(status=4)) is True
    assert service._should_delete_agent_task(_Request(approval_status="rejected")) is True
    assert service._should_delete_agent_task(_Request(current_stage_code="cancelled")) is True
    assert service._should_delete_agent_task(_Request()) is False


@pytest.mark.asyncio
async def test_notify_task_deleted_posts_status_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    _Client.posts = []
    monkeypatch.setenv("PROCUREMENT_AI_BASE_URL", "http://agent.test/")
    monkeypatch.setenv("PROCUREMENT_TOKEN", "token-1")
    monkeypatch.setattr(sync_module.httpx, "AsyncClient", _Client)

    result = await ProcurementAgentIntakeTaskSyncService.notify_task_deleted(
        {"requestId": 460, "requestNo": "PR20260623001"},
        status="deleted",
    )

    assert result == {"skipped": False, "status_code": 202}
    assert _Client.posts[0]["url"] == "http://agent.test/api/external/procurement-intake-tasks/status"
    assert _Client.posts[0]["headers"] == {"x-procurement-token": "token-1"}
    assert _Client.posts[0]["json"]["requestId"] == 460
    assert _Client.posts[0]["json"]["deleted"] is True
    assert _Client.posts[0]["json"]["status"] == "deleted"


@pytest.mark.asyncio
async def test_reconcile_agent_tasks_deletes_missing_and_terminal_tasks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _Client.posts = []
    _Client.get_payload = {
        "tasks": [
            {"requestNo": "PR-MISSING"},
            {"requestNo": "PR-DELETED"},
            {"requestNo": "PR-ACTIVE"},
        ]
    }
    monkeypatch.setenv("PROCUREMENT_AI_BASE_URL", "http://agent.test")
    monkeypatch.setattr(sync_module.httpx, "AsyncClient", _Client)

    async def fake_resolve(cls: Any, _db: Any, task: dict[str, Any]) -> _Request | None:
        request_no = task.get("requestNo")
        if request_no == "PR-MISSING":
            return None
        if request_no == "PR-DELETED":
            return _Request(id=2, request_no="PR-DELETED", is_deleted=1)
        return _Request(id=3, request_no="PR-ACTIVE")

    monkeypatch.setattr(
        ProcurementAgentIntakeTaskSyncService,
        "_resolve_purchase_request",
        classmethod(fake_resolve),
    )

    result = await ProcurementAgentIntakeTaskSyncService.reconcile_agent_tasks(object())  # type: ignore[arg-type]

    assert result == {"skipped": False, "checkedCount": 3, "deletedCount": 2}
    assert [item["json"]["status"] for item in _Client.posts] == ["not_found", "deleted"]
