"""审批展示 payload 的通用取值与行数据规范化。"""

from __future__ import annotations

import hashlib
import json
from typing import Any

DESIGN_MANAGER_APPROVAL_PROFILE = "design_manager_approval"
PURCHASE_MANAGER_APPROVAL_PROFILE = "purchase_manager_approval"
GENERAL_MANAGER_PRICE_APPROVAL_PROFILE = "general_manager_price_approval"


def approval_label(profile: str) -> str:
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
        return "采购主管审批"
    if profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        return "价格审批"
    return "设计主管审批"


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def approval_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "requestId": first_non_empty(row, "requestId", "id") or "-",
        "requestNo": first_non_empty(row, "requestNo", "businessNo", "orderNo") or "-",
        "title": first_non_empty(row, "title", "moldCode", "moldNo", "applyUserName") or "-",
        "taskId": first_non_empty(row, "taskId"),
        "sourceMode": first_non_empty(row, "sourceMode"),
        "approvalIds": first_non_empty(row, "approvalIds", "approval_ids"),
    }


def approval_request_info(detail: dict[str, Any]) -> dict[str, Any]:
    request = detail.get("request")
    if isinstance(request, dict):
        return request
    data = detail.get("data")
    if isinstance(data, dict):
        nested = data.get("request")
        if isinstance(nested, dict):
            return nested
    return {}


def approval_task_info(detail: dict[str, Any]) -> dict[str, Any]:
    task = detail.get("task")
    if isinstance(task, dict):
        return task
    data = detail.get("data")
    if isinstance(data, dict):
        nested = data.get("task")
        if isinstance(nested, dict):
            return nested
    return {}


def approval_request_no(payload: dict[str, Any]) -> Any:
    request = approval_request_info(payload)
    detail = payload.get("detail") if isinstance(payload.get("detail"), dict) else {}
    result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    return (
        first_non_empty(payload, "requestNo", "businessNo", "orderNo")
        or first_non_empty(request, "requestNo", "businessNo", "orderNo")
        or (approval_request_no(detail) if detail else None)
        or first_non_empty(result, "requestNo", "businessNo", "orderNo")
    )


def approval_detail_rows(detail: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("details", "items", "rows", "materialRows", "previewRows", "pendingDetails"):
        rows = list_dicts(detail.get(key))
        if rows:
            return [approval_detail_row(row) for row in rows]
    data = detail.get("data")
    return approval_detail_rows(data) if isinstance(data, dict) else []


def approval_detail_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "seq": first_non_empty(row, "seq", "rowIndex", "row_index", "rowNo", "row_no", "序号") or "-",
        "materialNo": first_non_empty(
            row,
            "materialNo",
            "material_no",
            "itemCodeFull",
            "item_code_full",
            "itemCode",
            "item_code",
            "partNo",
            "part_no",
            "code",
            "编号",
            "编码",
        )
        or "-",
        "materialName": first_non_empty(
            row,
            "materialName",
            "material_name",
            "itemName",
            "item_name",
            "partName",
            "part_name",
            "name",
            "名称",
        )
        or "-",
        "materialMark": first_non_empty(
            row,
            "materialMark",
            "material_mark",
            "material",
            "mark",
            "steelMark",
            "steel_mark",
            "材质",
            "材料",
        )
        or "-",
        "specification": first_non_empty(
            row,
            "specification",
            "specRaw",
            "spec_raw",
            "spec",
            "model",
            "size",
            "规格",
            "尺寸",
        )
        or "-",
        "quantity": first_non_empty(row, "quantity", "qty", "数量") or "-",
        "imageStatus": _image_status(row),
        "imagePreviewUrl": first_non_empty(
            row,
            "imagePreviewUrl",
            "image_preview_url",
            "drawingPreviewUrl",
            "drawing_preview_url",
            "previewUrl",
            "preview_url",
        ),
        "imageDownloadUrl": first_non_empty(
            row,
            "imageDownloadUrl",
            "image_download_url",
            "drawingDownloadUrl",
            "drawing_download_url",
            "downloadUrl",
            "download_url",
        ),
        "imageFileName": first_non_empty(
            row,
            "imageFileName",
            "image_file_name",
            "drawingFileName",
            "drawing_file_name",
            "fileName",
            "file_name",
        ),
        "idleDecision": first_non_empty(
            row,
            "scrapDecisionLabel",
            "scrap_decision_label",
            "scrapMatchSummary",
            "scrap_match_summary",
            "idleMatch",
            "scrapMatch",
        )
        or "-",
        "statusLabel": first_non_empty(row, "statusLabel", "status_label", "status", "状态") or "-",
        "supplierName": first_non_empty(row, "supplierName", "supplier_name", "supplier", "供应商") or "-",
    }


def _image_status(row: dict[str, Any]) -> str:
    status = first_non_empty(
        row,
        "imageStatus",
        "image_status",
        "drawingFlag",
        "drawing_flag",
        "drawingNo",
        "drawing_no",
        "图纸",
        "图片",
    )
    if status not in (None, ""):
        return str(status)
    url = first_non_empty(
        row,
        "imagePreviewUrl",
        "image_preview_url",
        "drawingPreviewUrl",
        "drawing_preview_url",
        "imageDownloadUrl",
        "image_download_url",
        "drawingDownloadUrl",
        "drawing_download_url",
    )
    return "有图" if url else "无图"
