"""设计上传/修模导入 payload 适配。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from backend.app.modules.procurement.adapters.design_import_mold_repair_payloads import (
    mold_repair_display_filename,
    mold_repair_factory_model,
    mold_repair_state,
)
from backend.app.modules.procurement.adapters.design_import_payload_utils import (
    first_non_empty,
    int_or_none,
    json_snapshot,
    list_any,
    list_dicts,
    stable_hash,
)


def design_import_state(
    *,
    session_id: str,
    file_path: Path,
    original_filename: str,
    parse_result: dict[str, Any],
    ai_check_result: dict[str, Any],
    sheet_type: str,
    created_at: str,
    design_order_type: str = "new_model",
    design_order_sub_type: str | None = None,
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
        "designOrderType": normalize_design_order_type(design_order_type),
        "designOrderSubType": design_order_sub_type or "",
        "expectedDate": first_non_empty(parse_result, "expectedDate", "expected_date"),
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
        "processName": first_non_empty(result, "processName"),
        "currentNodeName": first_non_empty(result, "currentNodeName"),
        "updatedAt": updated_at,
    }


def design_import_with_launch_config(current: dict[str, Any], launch_config: dict[str, Any]) -> dict[str, Any]:
    return {**current, "launchConfig": launch_config} if launch_config else current


def design_import_confirm_payload(current: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    parse_result = current.get("parseResult") if isinstance(current.get("parseResult"), dict) else {}
    approver_overrides = [
        normalize_approver_override(item)
        for item in list_dicts(payload.get("approverOverrides") or payload.get("approver_overrides"))
    ]
    approver_overrides.extend(approver_overrides_from_fields(payload))
    approver_overrides = [item for item in approver_overrides if item]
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
        "expectedDate": payload.get("expectedDate") or current.get("expectedDate") or parse_result.get("expectedDate") or "",
        "approverOverrides": approver_overrides,
        "selectedApprovers": list_dicts(payload.get("selectedApprovers") or payload.get("selected_approvers")),
        "hasExistingPurchaseContext": bool(parse_result.get("hasExistingPurchaseContext")),
        "idempotencyKey": current.get("idempotencyKey"),
    }


def normalize_approver_override(item: dict[str, Any]) -> dict[str, Any]:
    node_code = str(first_non_empty(item, "nodeCode", "node_code") or "").strip()
    if not node_code:
        return {}
    role_ids = normalize_id_list(first_non_empty(item, "roleIds", "role_ids"))
    user_ids = normalize_id_list(first_non_empty(item, "userIds", "user_ids", "approverIds", "approver_ids"))
    return {"nodeCode": node_code, "roleIds": role_ids, "userIds": user_ids}


def approver_overrides_from_fields(payload: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for key, value in payload.items():
        if not str(key).startswith("approverUser:"):
            continue
        user_id = int_or_none(value)
        node_code = str(key).partition(":")[2].strip()
        if node_code and user_id is not None:
            result.append({"nodeCode": node_code, "roleIds": [], "userIds": [user_id]})
    return result


def normalize_id_list(value: Any) -> list[int]:
    if isinstance(value, list):
        values = value
    else:
        values = str(value or "").split(",")
    result: list[int] = []
    for item in values:
        item_id = int_or_none(item)
        if item_id is not None and item_id not in result:
            result.append(item_id)
    return result


def normalize_design_import_mode(value: Any) -> str:
    return "append_request" if str(value or "").strip() == "append_request" else "new_request"


def normalize_design_order_type(value: Any) -> str:
    return (
        "repair_other"
        if str(value or "").strip()
        in {
            "repair_other",
            "repair_model",
            "change_model",
            "customer_change",
            "process_abnormal",
            "process_improve",
            "repair",
            "other",
        }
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
