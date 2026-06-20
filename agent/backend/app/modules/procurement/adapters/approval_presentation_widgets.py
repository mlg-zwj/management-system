"""审批会话 widget payload 构造。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.approval_presentation_common import (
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
    label = "采购审批详情" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计审批详情"
    request_no = approval_request_no(detail) or "-"
    return {
        "id": f"approval-detail:{profile}:{stable_hash(detail)}",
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
            "emptyText": "暂未返回明细",
        }],
    }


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
