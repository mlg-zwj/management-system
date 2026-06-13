from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.services.session_state import SessionSnapshot


def test_design_import_state_prefers_original_filename_for_display() -> None:
    service = object.__new__(AgentService)
    snapshot = SessionSnapshot(id=uuid4(), user_id=uuid4(), title="采购会话", state={})

    state = service._design_import_state(
        snapshot=snapshot,
        file_path=Path("e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"),
        original_filename="M250238-P4-五金请购单.XLSX",
        parse_result={
            "sessionId": 12,
            "fileName": "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX",
            "sheetType": "hardware",
            "canImport": True,
            "previewRows": [{"materialName": "螺丝", "quantity": 2}],
        },
        ai_check_result={},
        sheet_type="hardware",
    )

    assert state["fileName"] == "M250238-P4-五金请购单.XLSX"
    assert state["erpFileName"] == "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"
    assert (
        service._design_import_message(state)
        == "设计文件 M250238-P4-五金请购单.XLSX 已解析完成，可提交采购申请。"
    )
    assert "M250238-P4-五金请购单.XLSX" in service._design_import_widget(state)["title"]


def test_design_import_display_filename_strips_generated_prefix_for_legacy_state() -> None:
    service = object.__new__(AgentService)

    assert (
        service._design_import_display_filename(
            {"fileName": "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"}
        )
        == "M250238-P4_.XLSX"
    )
