"""修模导入 payload 适配。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from backend.app.modules.procurement.adapters.design_import_payload_utils import (
    first_non_empty,
    int_or_none,
    json_snapshot,
    list_any,
    list_dicts,
)


def mold_repair_state(
    *,
    file_path: Path,
    original_filename: str,
    result: dict[str, Any],
    created_at: str,
) -> dict[str, Any]:
    exceptions = list_dicts(result.get("exceptions"))
    total_exceptions = int_or_none(first_non_empty(result, "totalExceptions", "total_exceptions"))
    original_display_name = mold_repair_display_filename(original_filename)
    result_display_name = mold_repair_display_filename(first_non_empty(result, "fileName", "file_name"))
    file_name = (
        original_display_name
        if original_display_name and original_display_name != "design_upload"
        else result_display_name or mold_repair_display_filename(file_path.name)
    )
    factory_model = (
        mold_repair_factory_model(file_name)
        or mold_repair_factory_model(first_non_empty(result, "factoryModel", "factory_model"))
        or ""
    )
    return json_snapshot(
        {
            "fileName": file_name,
            "filePath": str(file_path),
            "sheetType": "mold_repair",
            "status": "reported",
            "factoryModel": factory_model,
            "oldDxf": first_non_empty(result, "oldDxf", "old_dxf"),
            "summaryModify": int_or_none(first_non_empty(result, "summaryModify", "summary_modify")) or 0,
            "summaryAdd": int_or_none(first_non_empty(result, "summaryAdd", "summary_add")) or 0,
            "summaryDelete": int_or_none(first_non_empty(result, "summaryDelete", "summary_delete")) or 0,
            "totalExceptions": total_exceptions if total_exceptions is not None else len(exceptions),
            "exceptions": exceptions,
            "warnings": list_any(result.get("warnings")),
            "message": str(result.get("message") or ""),
            "result": result,
            "createdAt": created_at,
            "updatedAt": created_at,
        }
    )


def mold_repair_display_filename(value: Any) -> str:
    name = re.split(r"[\\/]", str(value or ""))[-1].strip()
    while True:
        cleaned = re.sub(r"^[0-9a-fA-F]{32}_+", "", name)
        if cleaned == name:
            return cleaned
        name = cleaned


def mold_repair_factory_model(value: Any) -> str:
    text = mold_repair_display_filename(value)
    if not text:
        return ""
    stem = Path(text).stem
    match = re.search(r"[A-Za-z]\d+(?:[-_][A-Za-z0-9]+)*-P\d+", stem, re.IGNORECASE)
    if match:
        return match.group(0).replace("_", "-")
    return re.sub(r"[-_]*(?:修改|修模|改模)?[-_]*$", "", stem)
