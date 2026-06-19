from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.app.modules.procurement.handlers import design_import_mold_repair
from backend.app.services.session_state import SessionSnapshot


def run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


class FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot
        self.patches: list[dict[str, Any]] = []

    async def patch_state(self, session_id: str, patch: dict[str, Any]) -> SessionSnapshot:
        assert session_id == str(self.snapshot.id)
        self.patches.append(patch)
        self.snapshot.state = {**self.snapshot.state, **patch}
        return self.snapshot

    async def get_session(self, session_id: str) -> SessionSnapshot:
        assert session_id == str(self.snapshot.id)
        return self.snapshot


class FakeDeps:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.session_state = FakeSessionState(snapshot)
        self.upload_calls: list[dict[str, Any]] = []
        self.published: list[dict[str, Any]] = []
        self.assistant_calls: list[dict[str, Any]] = []

    def upload_mold_repair_drawing(
        self,
        *,
        base_url: str,
        token: str,
        timeout: float,
        file_path: Path,
        original_filename: str,
    ) -> dict[str, Any]:
        self.upload_calls.append(
            {
                "base_url": base_url,
                "token": token,
                "timeout": timeout,
                "file_path": file_path,
                "original_filename": original_filename,
            }
        )
        return {"reportId": 7, "fileName": original_filename}

    async def publish(self, event: str, **kwargs: Any) -> None:
        self.published.append({"event": event, **kwargs})

    async def assistant_only(self, **kwargs: Any) -> dict[str, Any]:
        self.assistant_calls.append(kwargs)
        return kwargs

    def procurement_failure_message(self, exc: Exception) -> str:
        return f"ERP 失败：{exc}"


def snapshot_with_state() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="修模上传",
        state={"status": "created"},
    )


def test_upload_procurement_mold_repair_records_state_and_returns_widget() -> None:
    snapshot = snapshot_with_state()
    deps = FakeDeps(snapshot)

    result = run(
        design_import_mold_repair.upload_procurement_mold_repair(
            snapshot=snapshot,
            trace_id="trace-1",
            base_url="http://erp.local",
            token="erp-token",
            file_path=Path("upload.tmp"),
            original_filename="修模图.dxf",
            timeout=600.0,
            deps=deps,
        )
    )

    assert deps.upload_calls == [
        {
            "base_url": "http://erp.local",
            "token": "erp-token",
            "timeout": 600.0,
            "file_path": Path("upload.tmp"),
            "original_filename": "修模图.dxf",
        }
    ]
    assert deps.session_state.patches[0]["status"] == "procurement_design_mold_repair_reported"
    assert deps.published[0]["event"] == "workflow.procurement.design_mold_repair_reported"
    assert result["decision"] == "workflow.procurement.design_mold_repair.reported"
    assert result["status"] == "procurement_design_mold_repair_reported"
    assert result["widgets"][0]["type"] == "procurement.design_mold_repair.report"


def test_upload_procurement_mold_repair_returns_failure_message() -> None:
    snapshot = snapshot_with_state()
    deps = FakeDeps(snapshot)

    def fail_upload(**_: Any) -> dict[str, Any]:
        raise RuntimeError("timeout")

    deps.upload_mold_repair_drawing = fail_upload  # type: ignore[method-assign]

    result = run(
        design_import_mold_repair.upload_procurement_mold_repair(
            snapshot=snapshot,
            trace_id="trace-2",
            base_url="http://erp.local",
            token="erp-token",
            file_path=Path("upload.tmp"),
            original_filename="修模图.dxf",
            timeout=600.0,
            deps=deps,
        )
    )

    assert deps.session_state.patches == []
    assert deps.published == []
    assert result["decision"] == "workflow.procurement.design_mold_repair.report_failed"
    assert result["assistant_message"] == "ERP 失败：timeout"
