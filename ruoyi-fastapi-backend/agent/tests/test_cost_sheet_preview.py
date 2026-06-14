from __future__ import annotations

from pathlib import Path

import openpyxl

from backend.app.services.cost_sheet_preview import parse_cost_sheet_preview


def test_parse_cost_sheet_preview_summarizes_chinese_headers(tmp_path: Path) -> None:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "核算清单"
    sheet.append(["排产人员核算清单"])
    sheet.append(["零件号", "数量", "材料费", "热处理费", "加工费合计", "费用总计"])
    sheet.append(["P001", 2, 10.5, 3, 7, 20.5])
    sheet.append(["P002", 3, 11.5, 4, 8, 23.5])
    sheet.append(["合计", 5, 22, 7, 15, 44])
    file_path = tmp_path / "cost_sheet.xlsx"
    workbook.save(file_path)

    preview = parse_cost_sheet_preview(
        file_path,
        original_filename="排产人员核算清单.xlsx",
        stored_filename="stored.xlsx",
        relative_path="tmp/cost_sheet/stored.xlsx",
        sheet_scope="first",
        preview_limit=2,
    )

    assert preview["readOnly"] is True
    assert preview["sheetCount"] == 1
    assert preview["sheets"][0]["headerRowIndex"] == 2
    assert preview["sheets"][0]["previewCount"] == 2
    assert preview["sheets"][0]["truncated"] is True

    totals = preview["summary"]["totals"]
    assert totals["quantity"]["sum"] == 5
    assert totals["material_fee"]["sum"] == 22
    assert totals["heat_treatment_fee"]["sum"] == 7
    assert totals["processing_fee_total"]["sum"] == 15
    assert totals["total_amount"]["sum"] == 44


def test_parse_cost_sheet_preview_can_parse_all_sheets(tmp_path: Path) -> None:
    workbook = openpyxl.Workbook()
    first = workbook.active
    first.title = "第一页"
    first.append(["零件号", "数量", "费用总计"])
    first.append(["P001", 1, 9])
    second = workbook.create_sheet("第二页")
    second.append(["零件号", "数量", "费用总计"])
    second.append(["P002", 4, 12])
    file_path = tmp_path / "multi.xlsx"
    workbook.save(file_path)

    preview = parse_cost_sheet_preview(
        file_path,
        original_filename="multi.xlsx",
        sheet_scope="all",
        preview_limit=10,
    )

    assert preview["parsedSheetCount"] == 2
    assert preview["summary"]["totals"]["quantity"]["sum"] == 5
    assert preview["summary"]["totals"]["total_amount"]["sum"] == 21
