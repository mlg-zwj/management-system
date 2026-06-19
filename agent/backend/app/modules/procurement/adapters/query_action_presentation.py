"""采购动作结果的会话展示适配。"""

from __future__ import annotations

from typing import Any


def action_message(result: dict[str, Any]) -> str:
    skill_name = str(result.get("skillName") or "procurement_action")
    status = str(result.get("status") or "")
    if status == "ok":
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        if skill_name == "followup_status":
            event_type = str(request.get("eventType") or request.get("event_type") or "")
            order_no = str(request.get("orderNo") or request.get("order_no") or "").strip()
            supplier_name = str(
                request.get("supplierName") or request.get("supplier_name") or ""
            ).strip()
            if event_type == "followup_inquiry_sent" or request.get("action") == "send_inquiry":
                target = supplier_name or "供应商"
                suffix = f"，订单 {order_no}" if order_no else ""
                return (
                    f"followup_status：已向供应商「{target}」发送跟单询问{suffix}。"
                    "当前暂未收到供应商回复。"
                )
            if event_type == "followup_exception" or request.get("action") == "report_exception":
                target = supplier_name or "供应商"
                suffix = f"，订单 {order_no}" if order_no else ""
                return f"followup_status：收到异常上报，已反馈给供应商「{target}」{suffix}。"
        response = result.get("response") if isinstance(result.get("response"), dict) else {}
        summary = (
            response.get("message")
            or response.get("msg")
            or response.get("summary")
            or "ERP 已接收该采购动作。"
        )
        return (
            f"已通过 ERP 当前用户执行采购动作：{skill_name}。\n"
            f"幂等键：{result.get('idempotencyKey') or '未返回'}。\n"
            f"{summary}"
        )
    message = str(result.get("message") or "ERP 未完成该采购动作。")
    return f"采购动作 {skill_name} 未执行成功：{message}"


def action_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    skill_name = str(result.get("skillName") or "procurement_action")
    status = str(result.get("status") or "")
    risk_level = "medium" if status == "ok" else "high"
    return [
        {
            "id": f"procurement-action-{skill_name}",
            "title": "调用 ERP 采购接口",
            "description": (
                f"动作：{skill_name}；状态：{status or 'unknown'}；"
                f"幂等键：{result.get('idempotencyKey') or '未生成'}。"
            ),
            "actionType": f"procurement.action.{skill_name}",
            "riskLevel": risk_level,
        }
    ]
