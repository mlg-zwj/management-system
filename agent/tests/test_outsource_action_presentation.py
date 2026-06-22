from __future__ import annotations

from backend.app.modules.outsource.adapters import action_presentation


def test_outsource_action_message_combines_message_and_followup_hint() -> None:
    message = action_presentation.outsource_action_message(
        {
            "status": "ok",
            "message": "项目决策已提交。",
            "followUpHint": "请稍后发起询价。",
        }
    )

    assert message == "项目决策已提交。\n请稍后发起询价。"


def test_outsource_action_ui_actions_open_material_ship_after_award() -> None:
    actions = action_presentation.outsource_action_ui_actions(
        {
            "status": "ok",
            "skillName": "award_order",
            "orderNo": "OO-1",
            "orderId": 88,
        }
    )

    assert actions == [
        {
            "id": "suggest-material-ship-OO-1",
            "title": "发料 OO-1",
            "description": "工单已生成，可安排原料发货",
            "actionType": "erp.page.open",
            "routePath": "/outsource/material-ship",
            "routeQuery": {"from": "agent", "autoOpen": "1", "order_id": "88"},
            "riskLevel": "medium",
        }
    ]


def test_outsource_action_ui_actions_report_failure() -> None:
    actions = action_presentation.outsource_action_ui_actions(
        {
            "status": "erp_error",
            "skillName": "material_ship",
            "message": "ERP 拒绝发料",
        }
    )

    assert actions == [
        {
            "id": "outsource-action-material_ship",
            "title": "执行material_ship失败",
            "description": "ERP 拒绝发料",
            "actionType": "outsource.action.material_ship",
            "riskLevel": "high",
        }
    ]
