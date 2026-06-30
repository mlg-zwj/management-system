"""采购/设计审批会话展示 payload 适配。"""

from __future__ import annotations

import json
from typing import Any

from backend.app.modules.procurement.adapters.approval_presentation_common import (
    DESIGN_MANAGER_APPROVAL_PROFILE,
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE,
    PURCHASE_MANAGER_APPROVAL_PROFILE,
    approval_label as _approval_label,
    approval_request_info,
    approval_request_no,
    approval_task_info,
    first_non_empty as _first_non_empty,
    int_or_none,
    list_dicts as _list_dicts,
    stable_hash as _stable_hash,
)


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
    return {"true": True, "1": True, "yes": True, "y": True, "false": False, "0": False, "no": False, "n": False}.get(text)


def approval_total(payload: Any, rows: list[dict[str, Any]]) -> int:
    parsed = (
        int_or_none(_first_non_empty(payload, "total", "count"))
        if isinstance(payload, dict)
        else None
    )
    return parsed if parsed is not None else len(rows)


def approval_selected_row(state: dict[str, Any], request_id: int) -> dict[str, Any]:
    for row in _list_dicts(state.get("rows")):
        if int_or_none(_first_non_empty(row, "requestId", "id")) == request_id:
            return row
    return {}


def approval_permission_message(profile: str) -> str:
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
        return "当前账号没有采购主管审批权限。"
    if profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        return "当前账号没有价格审批权限。"
    return "当前账号没有设计主管审批权限。"


def approval_list_message(profile: str, rows: list[dict[str, Any]]) -> str:
    label = _approval_label(profile)
    return f"已读取到 {len(rows)} 条{label}待办。" if rows else f"当前没有待处理的{label}待办。"


def approval_detail_message(profile: str, detail: dict[str, Any]) -> str:
    label = _approval_label(profile)
    request_no = approval_request_no(detail) or "当前申请"
    return f"已打开{label}详情：{request_no}。"


def approval_result_message(profile: str, result: dict[str, Any]) -> str:
    action = str(result.get("action") or "approve")
    request_no = approval_request_no(result) or str(result.get("requestId") or "当前申请")
    if profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        return f"价格审批已{'驳回' if action == 'reject' else '通过'}：{request_no}。"
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
        return f"采购主管已{'驳回' if action == 'reject' else '通过'}：{request_no}。"
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
        if action == "reject":
            return f"设计主管已驳回：{request_no}。"
        return f"设计主管已通过：{request_no}。"
    return f"审批动作已提交：{request_no}。"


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
    instance_id = (
        _first_non_empty(request_info, "instanceId")
        or _first_non_empty(detail, "instanceId")
        or _first_non_empty(selected, "instanceId")
    )
    process_code = (
        _first_non_empty(request_info, "processCode", "templateCode")
        or _first_non_empty(detail, "processCode", "templateCode")
        or _first_non_empty(selected, "processCode", "templateCode")
    )
    approval_ids = (
        _first_non_empty(request_info, "approvalIds", "approval_ids")
        or _first_non_empty(detail, "approvalIds", "approval_ids")
        or _first_non_empty(task_info, "approvalIds", "approval_ids")
        or _first_non_empty(selected, "approvalIds", "approval_ids")
    )
    if profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        values = {
            "action": "approve",
            "requestId": request_id,
            "approvalIds": approval_ids or [],
            "sourceMode": source_mode or "price_approval_group",
            "comment": "同意",
            "rejectSupported": True,
        }
        return {
            "id": f"approval-action:{profile}:{request_id or _stable_hash(detail)}:price-approval",
            "type": "form",
            "title": "通过价格审批",
            "message": "通过后会写入有效价格，并让采购拆单组返回可下单状态。",
            "actionType": "procurement.approval.action",
            "riskLevel": "medium",
            "schema": [
                {
                    "name": "action",
                    "label": "动作",
                    "type": "select",
                    "options": [
                        {"label": "通过", "value": "approve"},
                        {"label": "驳回", "value": "reject"},
                    ],
                },
                {"name": "comment", "label": "审批意见", "type": "textarea"},
            ],
            "values": values,
            "submitLabel": "提交价格审批",
        }
    if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
        values = {"action": "approve", "requestId": request_id, "comment": "同意", "rejectSupported": True}
        for key, value in (("taskId", task_id), ("sourceMode", source_mode), ("instanceId", instance_id), ("processCode", process_code)):
            if value not in (None, ""):
                values[key] = value
        return {
            "id": f"approval-action:{profile}:{request_id or _stable_hash(detail)}:{task_id or 'no-task'}",
            "type": "form",
            "title": "通过设计审批",
            "message": "通过后会流转到采购主管审批。",
            "actionType": "procurement.approval.action",
            "riskLevel": "medium",
            "schema": [],
            "values": values,
            "submitLabel": "通过审批",
        }
    values = {"action": "approve", "requestId": request_id, "comment": "同意"}
    for key, value in (("taskId", task_id), ("sourceMode", source_mode)):
        if value not in (None, ""):
            values[key] = value
    return {
        "id": f"approval-action:{profile}:{request_id or _stable_hash(detail)}:{task_id or 'no-task'}",
        "type": "form",
        "title": "提交审批",
        "message": "审批通过后会自动生成采购员拆单任务。",
        "actionType": "procurement.approval.action",
        "riskLevel": "medium",
        "schema": [
            {
                "name": "action",
                "label": "动作",
                "type": "select",
                "options": [
                    {"label": "通过", "value": "approve"},
                    {"label": "驳回", "value": "reject"},
                ],
            },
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
            "instanceId": _first_non_empty(row, "instanceId"),
            "processCode": _first_non_empty(row, "processCode", "templateCode"),
            "approvalIds": _first_non_empty(row, "approvalIds", "approval_ids"),
        }
        options.append({
            "label": str(value.get("requestNo") or f"审批 {index + 1}"),
            "value": json.dumps(
                {key: item for key, item in value.items() if item not in (None, "")},
                ensure_ascii=False,
            ),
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
