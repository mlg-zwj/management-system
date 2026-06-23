from __future__ import annotations

from pathlib import Path

from backend.app.modules.procurement.adapters import design_import_payloads
from backend.app.modules.procurement.adapters import design_import_presentation


def test_design_import_state_prefers_original_filename_for_display() -> None:
    state = design_import_payloads.design_import_state(
        session_id="session-1",
        file_path=Path("e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"),
        original_filename="M250238-P4-五金请购单.XLSX",
        parse_result={
            "sessionId": 12,
            "fileName": "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX",
            "sheetType": "hardware",
            "expectedDate": "2026-06-28",
            "canImport": True,
            "previewRows": [{"materialName": "螺丝", "quantity": 2}],
        },
        ai_check_result={},
        sheet_type="hardware",
        design_order_type="repair_other",
        design_order_sub_type="repair_model",
        created_at="2026-06-19T00:00:00+00:00",
    )

    assert state["fileName"] == "M250238-P4-五金请购单.XLSX"
    assert state["erpFileName"] == "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"
    assert (
        design_import_presentation.design_import_message(state)
        == "设计文件 M250238-P4-五金请购单.XLSX 已解析完成（修模，默认交期 2026-06-28），可提交设计审批。"
    )
    assert "M250238-P4-五金请购单.XLSX" in design_import_presentation.design_import_widget(state)["title"]
    assert state["expectedDate"] == "2026-06-28"


def test_design_import_display_filename_strips_generated_prefix_for_legacy_state() -> None:
    assert (
        design_import_payloads.design_import_display_filename(
            {"fileName": "e6177a5b5dd54cd4925eb8670ea5f156_M250238-P4_.XLSX"}
        )
        == "M250238-P4_.XLSX"
    )
