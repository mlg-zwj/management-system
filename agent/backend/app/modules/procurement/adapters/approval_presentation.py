"""采购/设计审批会话展示 payload 适配。"""

from __future__ import annotations

import hashlib
import json
from typing import Any

DESIGN_MANAGER_APPROVAL_PROFILE = "design_manager_approval"
PURCHASE_MANAGER_APPROVAL_PROFILE = "purchase_manager_approval"


def approval_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    if not isinstance(payload, dict):
        return []
    for key in ("rows", "records", "items", "list"):
        rows = payload.get(key)
        if isinstance(rows, list):
            return _list_dicts(rows)
    data = payload.get("data")
    return approval_rows(data) if isinstance(data, (dict, list)) else []


def current_approval_rows(profile: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if profile != DESIGN_MANAGER_APPROVAL_PROFILE:
        return rows
    return [row for row in rows if is_design_manager_todo_row(row)]


def is_design_manager_todo_row(row: dict[str, Any]) -> bool:
    can_approve = bool_or_none(row.get("canDesignApprove", row.get("can_design_approve")))
    if can_approve is False:
        return False
    if can_approve is True:
        return True
    approval_status = str(
        row.get("approvalStatus")
        or row.get("approval_status")
        or ""
    ).strip().lower()
    if approval_status in {"design_pending", "pending_design"}:
        return True
    if approval_status in {"pending", "approved", "rejected", "cancelled", "design_approved"}:
        return False
    status_text = " ".join(
        str(row.get(key) or "")
        for key in (
            "status",
            "statusLabel",
            "approvalStatus",
            "stageCode",
            "stageLabel",
            "currentStageCode",
            "currentStageLabel",
            "currentStatusLabel",
        )
    ).lower()
    if any(
        token in status_text
        for token in (
            "split_group",
            "supplier_decision",
            "receiving",
            "finish",
            "approved",
            "拆单分组",
            "供应商决策",
            "收货验收",
            "完工入库",
            "已审批",
            "已通过",
        )
    ):
        return False
    return any(token in status_text for token in ("design_pending", "pending_design", "设计待审"))


def bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def approval_total(payload: Any, rows: list[dict[str, Any]]) -> int:
    parsed = int_or_none(_first_non_empty(payload, "total", "count")) if isinstance(payload, dict) else None
    return parsed if parsed is not None else len(rows)


def approval_selected_row(state: dict[str, Any], request_id: int) -> dict[str, Any]:
    for row in _list_dicts(state.get("rows")):
        if int_or_none(_first_non_empty(row, "requestId", "id")) == request_id:
            return row
    return {}


def approval_permission_message(profile: str) -> str:
    return "当前 ERP 用户没有采购主管审批权限。" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "当前 ERP 用户没有设计主管审批权限。"


def approval_list_message(profile: str, rows: list[dict[str, Any]]) -> str:
    label = _approval_label(profile)
    return "" if rows else f"当前没有待处理的{label}待办。"


def approval_detail_message(profile: str, detail: dict[str, Any]) -> str:
    label = _approval_label(profile)
    request_no = approval_request_no(detail) or "当前申请"
    return f"已打开{label}详情：{request_no}。"


def approval_result_message(profile: str, result: dict[str, Any]) -> str:
    action = str(result.get("action") or "approve")
    request_no = approval_request_no(result) or str(result.get("requestId") or "当前申请")
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
        return f"采购主管已{'驳回' if action == 'reject' else '通过'}：{request_no}。"
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
        if action == "reject":
            return f"设计主管已驳回：{request_no}。"
        return f"设计主管已通过：{request_no}。"
    return f"审批动作已提交：{request_no}。"


def approval_list_widget(profile: str, rows: list[dict[str, Any]], total: int) -> dict[str, Any]:
    label = _approval_label(profile)
    return {
        "id": f"approval-list:{profile}:{_stable_hash(rows)}",
        "type": f"procurement.{profile}.list",
        "title": f"{label}待办",
        "badges": [label],
        "stats": [{"label": "待办", "value": total}],
        "sections": [{
            "title": "审批列表",
            "columns": [{"key": "requestId", "label": "ID"}, {"key": "requestNo", "label": "单号"}, {"key": "title", "label": "标题"}],
            "rows": [approval_row(row) for row in rows[:20]],
            "total": total,
            "truncated": len(rows) > 20,
        }],
    }


def approval_detail_widget(profile: str, detail: dict[str, Any]) -> dict[str, Any]:
    rows = approval_detail_rows(detail)
    label = "采购审批详情" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计审批详情"
    request_no = approval_request_no(detail) or "-"
    return {
        "id": f"approval-detail:{profile}:{_stable_hash(detail)}",
        "type": f"procurement.{profile}.detail",
        "title": f"{label}：{request_no}",
        "badges": [label],
        "stats": [{"label": "明细", "value": len(rows)}],
        "sections": [{
            "title": "明细预览",
            "columns": [
                {"key": "materialNo", "label": "编号"},
                {"key": "materialName", "label": "名称"},
                {"key": "materialMark", "label": "材质"},
                {"key": "specification", "label": "规格"},
                {"key": "quantity", "label": "数量"},
            ],
            "rows": rows,
            "total": len(rows),
            "truncated": False,
            "emptyText": "ERP 未返回明细",
        }],
    }


def approval_result_widget(profile: str, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"approval-result:{profile}:{result.get('idempotencyKey') or _stable_hash(result)}",
        "type": f"procurement.{profile}.result",
        "title": "审批结果",
        "badges": [str(result.get("action") or "approve"), "已提交"],
        "stats": [{"label": "requestId", "value": result.get("requestId") or "-"}],
        "sections": [{
            "title": "流转结果",
            "columns": [{"key": "label", "label": "字段"}, {"key": "value", "label": "内容"}],
            "rows": [
                {"label": "审批", "value": result.get("status")},
                {"label": "采购员任务", "value": "已生成" if result.get("buyerProjection") else "未生成"},
            ],
        }],
    }


def approval_action_interaction(
    profile: str,
    detail: dict[str, Any],
    selected: dict[str, Any],
) -> dict[str, Any]:
    request_info = approval_request_info(detail)
    task_info = approval_task_info(detail)
    request_id = (
        _first_non_empty(request_info, "requestId", "id")
        or _first_non_empty(detail, "requestId", "id")
        or _first_non_empty(selected, "requestId", "id")
    )
    task_id = (
        _first_non_empty(task_info, "taskId", "id")
        or _first_non_empty(detail, "taskId")
        or _first_non_empty(selected, "taskId")
    )
    source_mode = (
        _first_non_empty(task_info, "sourceMode")
        or _first_non_empty(detail, "sourceMode")
        or _first_non_empty(selected, "sourceMode")
    )
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
        return {
            "id": f"approval-action:{profile}:{request_id or _stable_hash(detail)}",
            "type": "form",
            "title": "通过设计审批",
            "message": "通过后会流转到采购主管审批。",
            "actionType": "procurement.approval.action",
            "riskLevel": "medium",
            "schema": [],
            "values": {"action": "approve", "requestId": request_id, "comment": "同意", "rejectSupported": True},
            "submitLabel": "通过审批",
        }
    values = {"action": "approve", "requestId": request_id, "comment": "同意"}
    if task_id not in (None, ""):
        values["taskId"] = task_id
    if source_mode not in (None, ""):
        values["sourceMode"] = source_mode
    return {
        "id": f"approval-action:{profile}:{request_id or _stable_hash(detail)}",
        "type": "form",
        "title": "提交审批",
        "message": "审批动作会提交 ERP。采购主管审批通过后会自动生成采购员拆单任务。",
        "actionType": "procurement.approval.action",
        "riskLevel": "medium",
        "schema": [
            {"name": "action", "label": "动作", "type": "select", "options": [{"label": "通过", "value": "approve"}, {"label": "驳回", "value": "reject"}]},
            {"name": "comment", "label": "审批意见", "type": "textarea"},
            {"name": "expectedDate", "label": "期望日期", "type": "date"},
        ],
        "values": values,
        "submitLabel": "提交审批",
    }


def approval_list_interaction(profile: str, rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    options = []
    for index, row in enumerate(rows[:20]):
        request_id = _first_non_empty(row, "requestId", "id")
        if request_id in (None, ""):
            continue
        value = {
            "requestId": request_id,
            "requestNo": _first_non_empty(row, "requestNo", "businessNo", "orderNo"),
            "taskId": _first_non_empty(row, "taskId", "id"),
            "sourceMode": _first_non_empty(row, "sourceMode"),
        }
        options.append({
            "label": str(value.get("requestNo") or f"审批 {index + 1}"),
            "value": json.dumps({key: item for key, item in value.items() if item not in (None, "")}, ensure_ascii=False),
        })
    if not options:
        return None
    return {
        "id": f"approval-detail-open:{profile}:{_stable_hash(options)}",
        "type": "select",
        "title": "查看审批详情",
        "message": "选择一条待办后查看详情。",
        "actionType": "procurement.approval.detail.open",
        "riskLevel": "low",
        "options": options,
        "defaultValue": options[0]["value"],
        "submitLabel": "查看详情",
    }


def approval_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "requestId": _first_non_empty(row, "requestId", "id") or "-",
        "requestNo": _first_non_empty(row, "requestNo", "businessNo", "orderNo") or "-",
        "title": _first_non_empty(row, "title", "moldCode", "moldNo", "applyUserName") or "-",
        "taskId": _first_non_empty(row, "taskId"),
        "sourceMode": _first_non_empty(row, "sourceMode"),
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
        _first_non_empty(payload, "requestNo", "businessNo", "orderNo")
        or _first_non_empty(request, "requestNo", "businessNo", "orderNo")
        or (approval_request_no(detail) if detail else None)
        or _first_non_empty(result, "requestNo", "businessNo", "orderNo")
    )


def approval_detail_rows(detail: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("details", "items", "rows", "materialRows", "previewRows", "pendingDetails"):
        rows = _list_dicts(detail.get(key))
        if rows:
            return [approval_detail_row(row) for row in rows]
    data = detail.get("data")
    return approval_detail_rows(data) if isinstance(data, dict) else []


def approval_detail_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "materialNo": _first_non_empty(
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
        "materialName": _first_non_empty(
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
        "materialMark": _first_non_empty(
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
        "specification": _first_non_empty(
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
        "quantity": _first_non_empty(row, "quantity", "qty", "数量") or "-",
    }


def _approval_label(profile: str) -> str:
    return "采购主管审批" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计主管审批"


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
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


def _stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
