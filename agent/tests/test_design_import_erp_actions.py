from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.modules.procurement.adapters import design_import_erp_actions


def test_parse_and_check_design_import_calls_parse_then_ai_check(monkeypatch: Any) -> None:
    calls: list[tuple[str, Any]] = []

    class FakeClient:
        def __init__(self, base_url: str, token: str, timeout: float | None = None) -> None:
            calls.append(("init", {"base_url": base_url, "token": token, "timeout": timeout}))

        def parse_design_file(
            self,
            file_path: Path,
            sheet_type: str,
            *,
            design_order_type: str = "new_model",
            design_order_sub_type: str | None = None,
        ) -> dict[str, Any]:
            calls.append(
                (
                    "parse",
                    {
                        "file": file_path.name,
                        "sheetType": sheet_type,
                        "designOrderType": design_order_type,
                        "designOrderSubType": design_order_sub_type,
                    },
                )
            )
            return {"rows": [{"name": "A"}], "sheetType": sheet_type}

        def ai_check(self, parse_result: dict[str, Any]) -> dict[str, Any]:
            calls.append(("ai_check", parse_result))
            return {"ok": True}

    monkeypatch.setattr(design_import_erp_actions, "ProcurementApiClient", FakeClient)

    parse_result, ai_check_result = design_import_erp_actions.parse_and_check_design_import(
        base_url="http://erp.local",
        token="erp-token",
        file_path=Path("M250238-P4.xlsx"),
        sheet_type="purchase_request",
        design_order_type="repair_other",
        design_order_sub_type="repair_model",
    )

    assert parse_result["sheetType"] == "purchase_request"
    assert ai_check_result == {"ok": True}
    assert calls == [
        ("init", {"base_url": "http://erp.local", "token": "erp-token", "timeout": None}),
        (
            "parse",
            {
                "file": "M250238-P4.xlsx",
                "sheetType": "purchase_request",
                "designOrderType": "repair_other",
                "designOrderSubType": "repair_model",
            },
        ),
        ("ai_check", parse_result),
    ]


def test_upload_mold_repair_drawing_passes_original_filename(monkeypatch: Any) -> None:
    calls: list[tuple[str, Any]] = []

    class FakeClient:
        def __init__(self, base_url: str, token: str, timeout: float | None = None) -> None:
            calls.append(("init", {"base_url": base_url, "token": token, "timeout": timeout}))

        def upload_mold_repair_drawing(self, file_path: Path, original_filename: str) -> dict[str, Any]:
            calls.append(("upload", {"file": file_path.name, "original": original_filename}))
            return {"reportId": 7}

    monkeypatch.setattr(design_import_erp_actions, "ProcurementApiClient", FakeClient)

    result = design_import_erp_actions.upload_mold_repair_drawing(
        base_url="http://erp.local",
        token="erp-token",
        timeout=600.0,
        file_path=Path("upload.tmp"),
        original_filename="修模图.dxf",
    )

    assert result == {"reportId": 7}
    assert calls == [
        ("init", {"base_url": "http://erp.local", "token": "erp-token", "timeout": 600.0}),
        ("upload", {"file": "upload.tmp", "original": "修模图.dxf"}),
    ]


def test_confirm_import_passes_payload(monkeypatch: Any) -> None:
    calls: list[tuple[str, Any]] = []

    class FakeClient:
        def __init__(self, base_url: str, token: str, timeout: float | None = None) -> None:
            calls.append(("init", {"base_url": base_url, "token": token, "timeout": timeout}))

        def confirm_import(self, payload: dict[str, Any]) -> dict[str, Any]:
            calls.append(("confirm", payload))
            return {"status": "imported"}

    monkeypatch.setattr(design_import_erp_actions, "ProcurementApiClient", FakeClient)

    payload = {"fileName": "M250238-P4.xlsx", "importMode": "create"}
    result = design_import_erp_actions.confirm_import(
        base_url="http://erp.local",
        token="erp-token",
        payload=payload,
    )

    assert result == {"status": "imported"}
    assert calls == [
        ("init", {"base_url": "http://erp.local", "token": "erp-token", "timeout": None}),
        ("confirm", payload),
    ]
