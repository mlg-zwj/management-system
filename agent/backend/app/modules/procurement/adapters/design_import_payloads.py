"""设计上传/修模导入 payload 适配。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID


def design_import_state(
    *,
    session_id: str,
    file_path: Path,
    original_filename: str,
    parse_result: dict[str, Any],
    ai_check_result: dict[str, Any],
    sheet_type: str,
    created_at: str,
) -> dict[str, Any]:
    preview_rows = design_preview_rows(parse_result)
    errors = list_any(parse_result.get("errors")) + list_any(ai_check_result.get("errors"))
    missing = list_any(parse_result.get("missingItems")) + list_any(ai_check_result.get("missingItems"))
    can_import = bool(parse_result.get("canImport") is True and not errors and not missing)
    parse_session_id = parse_result.get("sessionId") or parse_result.get("parseSessionId")
    display_filename = design_import_display_filename(
        {
            "fileName": parse_result.get("fileName"),
            "originalFilename": original_filename,
        },
        fallback=file_path.name,
    )
    idempotency_key = stable_hash(
        {"sessionId": session_id, "fileName": original_filename, "parseSessionId": parse_session_id}
    )
    return {
        "fileName": display_filename,
        "displayFileName": display_filename,
        "originalFilename": original_filename,
        "erpFileName": parse_result.get("fileName"),
        "filePath": str(file_path),
        "parseSessionId": parse_session_id,
        "sheetType": parse_result.get("sheetType") or sheet_type,
        "status": "parsed",
        "parseResult": parse_result,
        "aiCheckResult": ai_check_result,
        "previewRows": preview_rows,
        "errors": errors,
        "warnings": list_any(parse_result.get("warnings")) + list_any(ai_check_result.get("warnings")),
        "missingItems": missing,
        "canImport": can_import,
        "importStatus": "pending" if can_import else "needs_fix",
        "idempotencyKey": idempotency_key,
        "createdAt": created_at,
        "updatedAt": created_at,
    }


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


def design_import_cancelled_state(current: dict[str, Any], updated_at: str) -> dict[str, Any]:
    return {**current, "importStatus": "cancelled", "updatedAt": updated_at}


def design_import_imported_state(
    *,
    current: dict[str, Any],
    import_payload: dict[str, Any],
    result: dict[str, Any],
    updated_at: str,
) -> dict[str, Any]:
    return {
        **current,
        "status": "imported",
        "importStatus": "imported",
        "confirmPayload": import_payload,
        "importResult": result,
        "requestId": first_non_empty(result, "requestId", "id", "purchaseRequestId"),
        "requestNo": first_non_empty(result, "requestNo", "businessNo", "purchaseRequestNo"),
        "updatedAt": updated_at,
    }


def design_import_confirm_payload(current: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    parse_result = current.get("parseResult") if isinstance(current.get("parseResult"), dict) else {}
    return {
        "sessionId": current.get("parseSessionId") or parse_result.get("sessionId") or parse_result.get("parseSessionId"),
        "parseSessionId": current.get("parseSessionId"),
        "fileName": design_import_display_filename(current),
        "sheetType": current.get("sheetType"),
        "moldCode": parse_result.get("moldCode") or parse_result.get("mold_code"),
        "previewRows": list_dicts(current.get("previewRows")),
        "remark": payload.get("remark"),
        "urgencyLevel": payload.get("urgencyLevel") or "normal",
        "importMode": normalize_design_import_mode(payload.get("importMode")),
        "designOrderType": normalize_design_order_type(payload.get("designOrderType")),
        "designOrderSubType": payload.get("designOrderSubType") or "",
        "hasExistingPurchaseContext": bool(parse_result.get("hasExistingPurchaseContext")),
        "idempotencyKey": current.get("idempotencyKey"),
    }


def normalize_design_import_mode(value: Any) -> str:
    return "append_request" if str(value or "").strip() == "append_request" else "new_request"


def normalize_design_order_type(value: Any) -> str:
    return (
        "repair_other"
        if str(value or "").strip()
        in {"repair_other", "customer_change", "process_abnormal", "process_improve", "repair", "other"}
        else "new_model"
    )


def design_preview_rows(parse_result: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("previewRows", "preview_rows", "rows", "items", "details"):
        rows = parse_result.get(key)
        if isinstance(rows, list):
            return list_dicts(rows)
    data = parse_result.get("data")
    return design_preview_rows(data) if isinstance(data, dict) else []


def design_import_preview_row(row: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "materialNo": first_non_empty(row, "materialNo", "material_no", "itemCode", "partNo") or f"#{index + 1}",
        "materialName": first_non_empty(row, "materialName", "material_name", "itemName", "partName") or "-",
        "specification": first_non_empty(row, "specification", "spec", "model") or "-",
        "quantity": first_non_empty(row, "quantity", "qty") or "-",
    }


def duplicate_design_upload_record(errors: list[Any]) -> tuple[str, str] | None:
    for error in errors:
        text = str(error)
        if "duplicate upload" not in text.lower():
            continue
        match = re.search(r"\bPR[A-Za-z0-9_.-]+\b", text)
        if match:
            return "采购申请", match.group(0)
        match = re.search(r"\bDOD[A-Za-z0-9_.-]+\b", text)
        if match:
            return "设计草稿", match.group(0)
        _, _, suffix = text.partition(":")
        duplicate_no = suffix.strip()
        if duplicate_no and duplicate_no.lower() not in {"none", "null", "-"}:
            return "上传记录", duplicate_no
        return "相同上传记录", ""
    return None


def design_import_display_filename(state: dict[str, Any], *, fallback: str = "-") -> str:
    value = (
        first_non_empty(state, "displayFileName", "originalFilename", "original_filename")
        or first_non_empty(state, "fileName", "file_name")
        or fallback
    )
    return strip_generated_upload_prefix(str(value or fallback).strip()) or fallback


def strip_generated_upload_prefix(file_name: str) -> str:
    generated_prefix_pattern = r"^(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_"
    return re.sub(generated_prefix_pattern, "", file_name, flags=re.IGNORECASE)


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


def list_any(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def json_snapshot(value: Any) -> Any:
    seen: set[int] = set()

    def normalize(item: Any) -> Any:
        if item is None or isinstance(item, (str, int, float, bool)):
            return item
        if isinstance(item, datetime):
            return item.isoformat()
        if isinstance(item, UUID):
            return str(item)
        if isinstance(item, dict):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return {str(key): normalize(child) for key, child in item.items()}
            finally:
                seen.remove(object_id)
        if isinstance(item, (list, tuple, set)):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return [normalize(child) for child in item]
            finally:
                seen.remove(object_id)
        return str(item)

    return normalize(value)
