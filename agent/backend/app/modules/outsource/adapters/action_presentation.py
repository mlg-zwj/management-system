"""委外写操作结果展示适配。"""

from __future__ import annotations

from typing import Any


def outsource_action_message(result: dict[str, Any]) -> str:
    status = str(result.get("status") or "")
    message = str(result.get("message") or "").strip()
    follow_up = str(result.get("followUpHint") or "").strip()
    if status in {"ok", "partial"}:
        parts = [part for part in (message, follow_up) if part]
        return "\n".join(parts) if parts else "委外操作已提交。"
    return message or "委外操作未成功，请检查项目号/模具号和动作意图后重试。"


def outsource_action_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    skill_name = str(result.get("skillName") or "outsource_action")
    status = str(result.get("status") or "")
    project_no = str(result.get("projectNo") or "").strip()
    order_no = str(result.get("orderNo") or "").strip()

    if status not in {"ok", "partial"}:
        return [
            {
                "id": f"outsource-action-{skill_name}",
                "title": f"执行{skill_name}失败",
                "description": str(result.get("message") or "操作未成功"),
                "actionType": f"outsource.action.{skill_name}",
                "riskLevel": "high",
            }
        ]

    actions: list[dict[str, Any]] = []
    if skill_name == "submit_decision" and project_no:
        actions.append({
            "id": f"suggest-inquiry-{project_no}",
            "title": f"发起询价 {project_no}",
            "description": "项目已决策，可向加工商发送询价",
            "actionType": "chat.suggested_question.send",
            "prompt": f"{project_no} 询价加工商",
            "riskLevel": "medium",
        })
    elif skill_name == "batch_inquiry" and project_no:
        actions.append({
            "id": f"suggest-check-quotes-{project_no}",
            "title": f"查看 {project_no} 报价",
            "description": "等待加工商回复报价",
            "actionType": "chat.suggested_question.send",
            "prompt": f"{project_no} 查看报价",
            "riskLevel": "low",
        })
        actions.append({
            "id": f"suggest-award-{project_no}",
            "title": f"定标 {project_no}",
            "description": "收到报价后可定标选标",
            "actionType": "chat.suggested_question.send",
            "prompt": f"{project_no} 定标",
            "riskLevel": "medium",
        })
    elif skill_name == "award_order" and order_no:
        order_id = result.get("orderId") or result.get("order_id")
        ship_query: dict[str, Any] = {"from": "agent", "autoOpen": "1"}
        if order_id:
            ship_query["order_id"] = str(order_id)
        else:
            ship_query["orderNo"] = order_no
        actions.append({
            "id": f"suggest-material-ship-{order_no}",
            "title": f"发料 {order_no}",
            "description": "工单已生成，可安排原料发货",
            "actionType": "erp.page.open",
            "routePath": "/outsource/material-ship",
            "routeQuery": ship_query,
            "riskLevel": "medium",
        })
    elif skill_name == "material_ship" and order_no:
        actions.append({
            "id": f"suggest-progress-{order_no}",
            "title": f"查看 {order_no} 进度",
            "description": "原料已发出，可跟踪加工进度",
            "actionType": "chat.suggested_question.send",
            "prompt": f"{order_no} 进度怎么样",
            "riskLevel": "low",
        })
    elif skill_name == "product_receipt" and order_no:
        actions.append({
            "id": f"suggest-check-order-{order_no}",
            "title": f"查看 {order_no} 详情",
            "description": "成品已收货",
            "actionType": "chat.suggested_question.send",
            "prompt": f"查 {order_no}",
            "riskLevel": "low",
        })

    if not actions:
        actions.append({
            "id": f"outsource-action-{skill_name}",
            "title": f"{skill_name} 已完成",
            "description": (
                f"动作：{skill_name}"
                + (f"；项目：{project_no}" if project_no else "")
                + (f"；工单：{order_no}" if order_no else "")
            ),
            "actionType": f"outsource.action.{skill_name}",
            "riskLevel": "low",
        })
    return actions
