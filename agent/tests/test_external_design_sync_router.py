from __future__ import annotations

import asyncio
from typing import Any

from backend.app.routers.external_design_sync import ExternalDesignStatusBody, sync_external_design_status


class _FakeAgentTasks:
    def __init__(self) -> None:
        self.upserts: list[dict[str, Any]] = []

    async def upsert_task_by_source(self, body: Any, *, event_type: str) -> Any:
        self.upserts.append({"body": body, "event_type": event_type})
        return body


def _run(awaitable):
    return asyncio.run(awaitable)


def test_external_design_status_projects_material_and_design_import_tasks() -> None:
    agent_tasks = _FakeAgentTasks()

    result = _run(
        sync_external_design_status(
            ExternalDesignStatusBody(
                status="import_issue",
                parseSessionId="parse-1",
                fileName="upload.xlsx",
                missingItems=[{"material": "SKH-51"}],
            ),
            agent_tasks,  # type: ignore[arg-type]
        )
    )

    assert result == {"ok": True, "status": "import_issue", "taskCount": 2}
    assert [item["body"].role_key for item in agent_tasks.upserts] == ["material_user", "design_user"]
    assert {item["event_type"] for item in agent_tasks.upserts} == {"design_import.issue.projected"}


def test_external_design_status_closes_rework_on_resubmit() -> None:
    agent_tasks = _FakeAgentTasks()

    result = _run(
        sync_external_design_status(
            ExternalDesignStatusBody(
                status="resubmitted",
                requestId=18,
                requestNo="PR202606230001",
            ),
            agent_tasks,  # type: ignore[arg-type]
        )
    )

    assert result == {"ok": True, "status": "resubmitted", "taskCount": 1}
    task = agent_tasks.upserts[0]["body"]
    assert task.task_type == "design_upload_rework"
    assert task.role_key == "design_user"
    assert task.status == "done"
    assert task.source_biz_id == "18"
    assert task.payload["status"] == "resubmitted"
