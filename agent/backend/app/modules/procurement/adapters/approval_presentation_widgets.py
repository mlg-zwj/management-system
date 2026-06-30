"""审批会话 widget payload 构造。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters import approval_context_cards
from backend.app.modules.procurement.adapters.approval_presentation_common import (
    GENERAL_MANAGER_PRICE_APPROVAL_PROFILE,
    PURCHASE_MANAGER_APPROVAL_PROFILE,
    approval_detail_rows,
    approval_label,
    approval_request_no,
    approval_row,
    stable_hash,
)


def approval_list_widget(profile: str, rows: list[dict[str, Any]], total: int) -> dict[str, Any]:
    label = approval_label(profile)
    return {
        "id": f"approval-list:{profile}:{stable_hash(rows)}",
        "type": f"procurement.{profile}.list",
        "title": f"{label}待办",
        "badges": [label],
        "stats": [{"label": "待办", "value": total}],
        "sections": [{
            "title": "审批列表",
            "columns": [
                {"key": "requestId", "label": "ID"},
                {"key": "requestNo", "label": "单号"},
                {"key": "title", "label": "标题"},
            ],
            "rows": [approval_row(row) for row in rows[:20]],
            "total": total,
            "truncated": len(rows) > 20,
        }],
    }


def approval_detail_widget(profile: str, detail: dict[str, Any]) -> dict[str, Any]:
    rows = approval_detail_rows(detail)
    if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
        label = "采购审批详情"
    elif profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        label = "价格审批详情"
    else:
        label = "设计审批详情"
    request_no = approval_request_no(detail) or "-"
    business_cards = approval_context_cards.approval_context_cards(detail)
    workflow_section = approval_workflow_section(detail)
    if profile == GENERAL_MANAGER_PRICE_APPROVAL_PROFILE:
        detail_section_title = "价格明细"
        detail_columns = [
            {"key": "seq", "label": "序号"},
            {"key": "materialNo", "label": "编码"},
            {"key": "materialName", "label": "名称"},
            {"key": "specification", "label": "规格"},
            {"key": "supplierName", "label": "供应商"},
            {"key": "beforePrice", "label": "原价"},
            {"key": "afterPrice", "label": "审批价"},
            {"key": "statusLabel", "label": "状态"},
        ]
    else:
        detail_section_title = "采购明细" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "物料明细"
        detail_columns = (
        [
            {"key": "seq", "label": "序号"},
            {"key": "materialNo", "label": "编码"},
            {"key": "materialName", "label": "名称"},
            {"key": "materialMark", "label": "材质"},
            {"key": "specification", "label": "规格"},
            {"key": "quantity", "label": "数量"},
            {"key": "statusLabel", "label": "状态"},
            {"key": "supplierName", "label": "供应商"},
        ]
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE
        else [
            {"key": "seq", "label": "序号"},
            {"key": "materialNo", "label": "编号"},
            {"key": "materialName", "label": "名称"},
            {"key": "imageStatus", "label": "图片"},
            {"key": "specification", "label": "规格"},
            {"key": "quantity", "label": "数量"},
            {"key": "idleDecision", "label": "闲置匹配"},
            {"key": "statusLabel", "label": "状态"},
        ]
        )
    return {
        "id": f"approval-detail:{profile}:{stable_hash(detail)}",
        "type": f"procurement.{profile}.detail",
        "title": f"{label}：{request_no}",
        "badges": [label],
        "stats": [{"label": "明细", "value": len(rows)}],
        "approvalContextCards": business_cards,
        "sections": [*([workflow_section] if workflow_section else []), {
            "title": detail_section_title,
            "columns": detail_columns,
            "rows": rows,
            "total": len(rows),
            "truncated": False,
            "emptyText": "暂未返回明细",
        }],
    }


def approval_workflow_section(detail: dict[str, Any]) -> dict[str, Any] | None:
    nodes = _list_dicts(detail.get("nodes"))
    records = _list_dicts(detail.get("records"))
    if not nodes:
        progress = detail.get("progress") if isinstance(detail.get("progress"), dict) else {}
        workflow = detail.get("workflow") if isinstance(detail.get("workflow"), dict) else {}
        nodes = _list_dicts(progress.get("nodes")) or _list_dicts(workflow.get("nodes"))
        records = records or _list_dicts(progress.get("records")) or _list_dicts(workflow.get("records"))
    if not nodes:
        return None
    rows = [*approval_submit_rows(records), *[approval_workflow_row(node) for node in nodes]]
    return {
        "title": "审批流程",
        "columns": [
            {"key": "nodeName", "label": "节点"},
            {"key": "statusLabel", "label": "状态"},
            {"key": "approvers", "label": "审批人员"},
            {"key": "actionUser", "label": "处理人"},
            {"key": "actionComment", "label": "意见"},
        ],
        "rows": rows,
        "total": len(rows),
        "emptyText": "暂未返回审批流程",
    }


def approval_submit_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        action = str(_first_non_empty(record, "action") or "").strip().lower()
        node_name = str(_first_non_empty(record, "nodeName", "node_name") or "").strip()
        if action != "submit" and node_name not in {"发起", "提交", "开始"}:
            continue
        submitter = _first_non_empty(record, "approverName", "approver_name", "operatorName", "operator_name") or "-"
        rows.append(
            {
                "nodeName": "设计上传提交",
                "statusLabel": "已通过",
                "approvers": str(submitter),
                "actionUser": str(submitter),
                "actionComment": _first_non_empty(record, "comment", "opinion") or "设计上传提交",
                "actionTime": _first_non_empty(record, "actionTime", "action_time", "createdAt", "created_at") or "-",
                "source": "record",
            }
        )
    return rows[:1]


def approval_workflow_row(node: dict[str, Any]) -> dict[str, Any]:
    return {
        "nodeName": _first_non_empty(node, "nodeName", "node_name") or "-",
        "statusLabel": workflow_status_label(_first_non_empty(node, "status")),
        "approvers": user_names(_list_dicts(node.get("pendingUsers")) or _list_dicts(node.get("approverUsers"))),
        "actionUser": _first_non_empty(node, "actionUserName", "action_user_name") or "-",
        "actionComment": _first_non_empty(node, "actionComment", "action_comment") or "-",
    }


def workflow_status_label(value: Any) -> str:
    status = str(value or "").strip().lower()
    return {
        "approved": "已通过",
        "pending": "待审批",
        "waiting": "待流转",
        "completed": "已结束",
        "rejected": "已驳回",
        "cancelled": "已取消",
    }.get(status, str(value or "-"))


def user_names(users: list[dict[str, Any]]) -> str:
    names = [
        str(_first_non_empty(user, "nickName", "nick_name", "userName", "user_name", "approverName") or "").strip()
        for user in users
    ]
    return "、".join(name for name in names if name) or "-"


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def approval_result_widget(profile: str, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"approval-result:{profile}:{result.get('idempotencyKey') or stable_hash(result)}",
        "type": f"procurement.{profile}.result",
        "title": "审批结果",
        "badges": [str(result.get("action") or "approve"), "已提交"],
        "stats": [{"label": "requestId", "value": result.get("requestId") or "-"}],
        "sections": [{
            "title": "流转结果",
            "columns": [{"key": "label", "label": "字段"}, {"key": "value", "label": "内容"}],
            "rows": [
                {"label": "审批", "value": result.get("status")},
                {
                    "label": "采购员任务",
                    "value": "已生成" if result.get("buyerProjection") else "未生成",
                },
            ],
        }],
    }
