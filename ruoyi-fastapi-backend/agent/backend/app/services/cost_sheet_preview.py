"""Read-only Excel preview for production cost sheets."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

SUMMARY_ALIASES: dict[str, dict[str, Any]] = {
    "processing_fee_total": {
        "label": "加工费合计",
        "aliases": ["加工费合计", "加工费总计", "加工费小计", "核算加工费合计"],
    },
    "heat_treatment_fee": {
        "label": "热处理费",
        "aliases": ["热处理费", "热处理费用", "核算热处理费"],
    },
    "material_fee": {
        "label": "材料费",
        "aliases": ["材料费", "材料费用", "材料金额", "材料总价", "材料合计", "核算材料费"],
    },
    "total_amount": {
        "label": "费用总计",
        "aliases": ["费用总计", "总计费用", "总费用", "总金额", "金额合计", "费用合计", "总计"],
    },
    "quantity": {
        "label": "数量",
        "aliases": ["数量", "件数", "qty", "quantity"],
    },
    "processing_fee": {
        "label": "加工费",
        "aliases": ["加工费", "核算加工费", "加工费用"],
    },
}

MAX_PREVIEW_LIMIT = 200
DEFAULT_PREVIEW_LIMIT = 200
MAX_HEADER_SCAN_ROWS = 30
SUMMARY_MARKERS = ("合计", "总计", "小计", "汇总")


@dataclass(frozen=True)
class WorkbookSheet:
    name: str
    rows: list[list[Any]]


def parse_cost_sheet_preview(
    file_path: Path,
    *,
    original_filename: str,
    stored_filename: str | None = None,
    relative_path: str | None = None,
    content_type: str | None = None,
    sheet_scope: str = "first",
    preview_limit: int = DEFAULT_PREVIEW_LIMIT,
) -> dict[str, Any]:
    """Parse an uploaded .xlsx/.xls file into a JSON-safe, read-only preview."""

    suffix = file_path.suffix.lower()
    if suffix not in {".xlsx", ".xls"}:
        raise ValueError("仅支持上传 .xlsx 或 .xls 文件。")

    bounded_limit = max(1, min(int(preview_limit or DEFAULT_PREVIEW_LIMIT), MAX_PREVIEW_LIMIT))
    normalized_scope = (
        "all" if str(sheet_scope or "").strip().lower() in {"all", "全部"} else "first"
    )
    sheets = _load_workbook(file_path)
    selected_sheets = sheets if normalized_scope == "all" else sheets[:1]
    parsed_sheets = [
        _parse_sheet(sheet, sheet_index=index, preview_limit=bounded_limit)
        for index, sheet in enumerate(selected_sheets)
    ]
    summary = _aggregate_summary(parsed_sheets)

    return {
        "type": "production_cost_sheet_preview",
        "readOnly": True,
        "file": {
            "originalFilename": original_filename,
            "storedFilename": stored_filename or file_path.name,
            "relativePath": relative_path,
            "sizeBytes": file_path.stat().st_size,
            "contentType": content_type,
            "suffix": suffix,
        },
        "sheetScope": normalized_scope,
        "previewLimit": bounded_limit,
        "sheetCount": len(sheets),
        "parsedSheetCount": len(parsed_sheets),
        "sheets": parsed_sheets,
        "summary": summary,
    }


def _load_workbook(file_path: Path) -> list[WorkbookSheet]:
    suffix = file_path.suffix.lower()
    if suffix == ".xlsx":
        return _load_xlsx(file_path)
    return _load_xls(file_path)


def _load_xlsx(file_path: Path) -> list[WorkbookSheet]:
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover - exercised only in incomplete envs
        raise RuntimeError("解析 .xlsx 需要安装 openpyxl。") from exc

    workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    try:
        sheets: list[WorkbookSheet] = []
        for worksheet in workbook.worksheets:
            rows = [_trim_row(list(row)) for row in worksheet.iter_rows(values_only=True)]
            sheets.append(WorkbookSheet(name=str(worksheet.title), rows=_trim_empty_tail(rows)))
        return sheets
    finally:
        workbook.close()


def _load_xls(file_path: Path) -> list[WorkbookSheet]:
    try:
        import xlrd
    except ImportError as exc:  # pragma: no cover - exercised only in incomplete envs
        raise RuntimeError("解析 .xls 需要安装 xlrd。") from exc

    workbook = xlrd.open_workbook(str(file_path))
    sheets: list[WorkbookSheet] = []
    for worksheet in workbook.sheets():
        rows = [
            _trim_row(
                [
                    _xls_cell_value(worksheet.cell(row_index, col_index))
                    for col_index in range(worksheet.ncols)
                ]
            )
            for row_index in range(worksheet.nrows)
        ]
        sheets.append(WorkbookSheet(name=str(worksheet.name), rows=_trim_empty_tail(rows)))
    return sheets


def _parse_sheet(sheet: WorkbookSheet, *, sheet_index: int, preview_limit: int) -> dict[str, Any]:
    rows = sheet.rows
    column_count = max((len(row) for row in rows), default=0)
    header_index = _detect_header_row(rows)
    header_row = rows[header_index] if header_index is not None else []
    headers = [_header_text(value) for value in header_row]
    columns = _build_columns(headers, column_count)
    matched_columns = _match_summary_columns(headers)
    data_start = (header_index + 1) if header_index is not None else 0
    data_rows = rows[data_start:]
    preview_rows = _build_preview_rows(
        data_rows,
        data_start=data_start,
        columns=columns,
        limit=preview_limit,
    )
    summary = _summarize_rows(data_rows, matched_columns)

    return {
        "index": sheet_index,
        "name": sheet.name,
        "rowCount": len(rows),
        "columnCount": column_count,
        "headerRowIndex": header_index + 1 if header_index is not None else None,
        "headers": headers,
        "columns": columns,
        "matchedColumns": _matched_columns_payload(matched_columns),
        "summary": summary,
        "rows": preview_rows,
        "previewCount": len(preview_rows),
        "truncated": _non_empty_row_count(data_rows) > len(preview_rows),
    }


def _detect_header_row(rows: list[list[Any]]) -> int | None:
    best_index: int | None = None
    best_score = 0
    for index, row in enumerate(rows[:MAX_HEADER_SCAN_ROWS]):
        texts = [_header_text(value) for value in row]
        non_empty_count = sum(1 for text in texts if text)
        if non_empty_count < 2:
            continue
        matched_count = len(_match_summary_columns(texts))
        score = matched_count * 10 + min(non_empty_count, 8)
        if score > best_score:
            best_index = index
            best_score = score
    if best_index is not None and best_score >= 10:
        return best_index
    for index, row in enumerate(rows[:MAX_HEADER_SCAN_ROWS]):
        if sum(1 for value in row if _header_text(value)) >= 2:
            return index
    return None


def _build_columns(headers: list[str], column_count: int) -> list[dict[str, Any]]:
    columns: list[dict[str, Any]] = []
    for index in range(column_count):
        header = headers[index] if index < len(headers) else ""
        columns.append(
            {
                "index": index + 1,
                "key": f"col_{index + 1}",
                "header": header or f"列{index + 1}",
                "rawHeader": header,
                "normalizedHeader": _normalize_header(header),
            }
        )
    return columns


def _build_preview_rows(
    rows: list[list[Any]],
    *,
    data_start: int,
    columns: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    preview: list[dict[str, Any]] = []
    for offset, row in enumerate(rows):
        if not _row_has_value(row):
            continue
        values: dict[str, Any] = {}
        display_values: dict[str, Any] = {}
        for column in columns:
            index = int(column["index"]) - 1
            cell_value = _json_cell(row[index] if index < len(row) else None)
            values[str(column["key"])] = cell_value
            display_values[str(column["header"])] = cell_value
        preview.append(
            {
                "rowIndex": data_start + offset + 1,
                "values": values,
                "displayValues": display_values,
            }
        )
        if len(preview) >= limit:
            break
    return preview


def _match_summary_columns(headers: list[str]) -> dict[str, list[int]]:
    matches: dict[str, list[int]] = {}
    for index, header in enumerate(headers):
        field = _match_summary_field(header)
        if field:
            matches.setdefault(field, []).append(index)
    return matches


def _match_summary_field(header: str) -> str | None:
    normalized = _normalize_header(header)
    if not normalized:
        return None
    for field, config in SUMMARY_ALIASES.items():
        aliases = [_normalize_header(alias) for alias in config["aliases"]]
        if normalized in aliases:
            return field
    for field, config in SUMMARY_ALIASES.items():
        for alias in config["aliases"]:
            normalized_alias = _normalize_header(alias)
            if len(normalized_alias) >= 3 and normalized_alias in normalized:
                return field
    return None


def _summarize_rows(rows: list[list[Any]], matched_columns: dict[str, list[int]]) -> dict[str, Any]:
    totals: dict[str, dict[str, Any]] = {}
    footer_rows: list[dict[str, Any]] = []
    for field, column_indexes in matched_columns.items():
        total = Decimal("0")
        numeric_count = 0
        non_numeric_count = 0
        for row_offset, row in enumerate(rows):
            if not _row_has_value(row):
                continue
            if _is_summary_row(row):
                footer_values = {
                    str(column_index + 1): _json_cell(
                        row[column_index] if column_index < len(row) else None
                    )
                    for column_index in column_indexes
                }
                footer_rows.append(
                    {"rowOffset": row_offset + 1, "field": field, "values": footer_values}
                )
                continue
            for column_index in column_indexes:
                value = row[column_index] if column_index < len(row) else None
                number = _number_value(value)
                if number is None:
                    if _json_cell(value) not in ("", None):
                        non_numeric_count += 1
                    continue
                total += number
                numeric_count += 1
        totals[field] = {
            "label": SUMMARY_ALIASES[field]["label"],
            "sum": _decimal_to_json(total),
            "count": numeric_count,
            "nonNumericCount": non_numeric_count,
            "columnIndexes": [index + 1 for index in column_indexes],
        }
    return {
        "totals": totals,
        "footerRows": footer_rows[:20],
    }


def _aggregate_summary(sheets: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, dict[str, Any]] = {}
    for sheet in sheets:
        sheet_totals = sheet.get("summary", {}).get("totals", {})
        if not isinstance(sheet_totals, dict):
            continue
        for field, item in sheet_totals.items():
            if not isinstance(item, dict):
                continue
            target = totals.setdefault(
                field,
                {
                    "label": (
                        item.get("label")
                        or SUMMARY_ALIASES.get(field, {}).get("label")
                        or field
                    ),
                    "sum": Decimal("0"),
                    "count": 0,
                    "nonNumericCount": 0,
                },
            )
            target["sum"] += _decimal_from_json(item.get("sum"))
            target["count"] += int(item.get("count") or 0)
            target["nonNumericCount"] += int(item.get("nonNumericCount") or 0)
    return {
        "totals": {
            field: {
                **{key: value for key, value in item.items() if key != "sum"},
                "sum": _decimal_to_json(item["sum"]),
            }
            for field, item in totals.items()
        }
    }


def _matched_columns_payload(matched_columns: dict[str, list[int]]) -> list[dict[str, Any]]:
    payload: list[dict[str, Any]] = []
    for field, indexes in matched_columns.items():
        payload.append(
            {
                "field": field,
                "label": SUMMARY_ALIASES[field]["label"],
                "columnIndexes": [index + 1 for index in indexes],
            }
        )
    return payload


def _xls_cell_value(cell: Any) -> Any:
    # xlrd's cell type constants are attributes on the imported module, but checking
    # by value keeps this helper independent from a runtime import in type checking.
    if getattr(cell, "ctype", None) in {0, 6}:
        return None
    return getattr(cell, "value", None)


def _trim_row(row: list[Any]) -> list[Any]:
    while row and _json_cell(row[-1]) == "":
        row.pop()
    return row


def _trim_empty_tail(rows: list[list[Any]]) -> list[list[Any]]:
    while rows and not _row_has_value(rows[-1]):
        rows.pop()
    return rows


def _row_has_value(row: list[Any]) -> bool:
    return any(_json_cell(value) not in ("", None) for value in row)


def _non_empty_row_count(rows: list[list[Any]]) -> int:
    return sum(1 for row in rows if _row_has_value(row))


def _is_summary_row(row: list[Any]) -> bool:
    texts = [_header_text(value) for value in row if _header_text(value)]
    head = " ".join(texts[:2])
    return any(marker in head for marker in SUMMARY_MARKERS)


def _header_text(value: Any) -> str:
    text = _json_cell(value)
    return str(text).strip() if text not in (None, "") else ""


def _normalize_header(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[()（）\[\]【】/\\:：_-]", "", text)
    text = text.replace("元", "").replace("￥", "").replace("¥", "")
    return text


def _number_value(value: Any) -> Decimal | None:
    if value in (None, "") or isinstance(value, bool) or isinstance(value, (date, datetime)):
        return None
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return Decimal(str(value))
    text = str(value).strip()
    if not text or text in {"-", "--", "/"}:
        return None
    negative = text.startswith("(") and text.endswith(")")
    cleaned = re.sub(r"[,\s￥¥元]", "", text.strip("()"))
    cleaned = cleaned.replace("，", "")
    try:
        number = Decimal(cleaned)
    except Exception:
        return None
    return -number if negative else number


def _decimal_to_json(value: Decimal) -> int | float:
    normalized = value.normalize()
    if normalized == normalized.to_integral():
        return int(normalized)
    return float(normalized)


def _decimal_from_json(value: Any) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    return Decimal(str(value))


def _json_cell(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return _decimal_to_json(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return ""
        return int(value) if value.is_integer() else value
    return value
