from __future__ import annotations

from backend.app.modules.scheduling.adapters import query_presentation


def test_preplan_summary_message_uses_structured_metrics() -> None:
    message = query_presentation.scheduling_preplan_summary_message(
        {
            "tasks": [{"sequence": 1}, {"sequence": 2}],
            "riskSummary": {
                "estimatedCompletionTime": "2026-06-20 18:00",
                "risk_level": "medium",
                "delayed_count": 1,
            },
            "outsourceSuggestions": [{"operation": "CNC"}],
        }
    )

    assert message == "共 2 道工序，预计完成 2026-06-20 18:00，风险等级 medium，委外建议 1 条，延期项 1。"


def test_preplan_widget_contains_tasks_risk_and_outsource_sections() -> None:
    widget = query_presentation.scheduling_preplan_widget(
        {
            "sessionId": "PP-20260619-001",
            "tasks": [
                {
                    "sequence": 1,
                    "operation_name": "CNC钻孔",
                    "resource_id": "CNC07",
                    "start_time": "09:00",
                    "end_time": "10:00",
                }
            ],
            "riskSummary": {
                "risk_level": "medium",
                "message": "CNC07 负载较高",
                "delayed_count": 1,
            },
            "outsourceSuggestions": [
                {
                    "operation_name": "热处理",
                    "resource_id": "HT01",
                    "reason": "资源冲突",
                    "suggestion": "转委外",
                }
            ],
        }
    )

    assert widget["id"] == "scheduling-preplan-PP-20260619-001"
    assert widget["sections"][0]["rows"][0]["operation"] == "CNC钻孔"
    assert widget["sections"][1]["rows"][0]["risk"] == "CNC07 负载较高"
    assert widget["sections"][2]["rows"][0]["suggestion"] == "转委外"


def test_route_adjustment_interaction_builds_high_risk_confirmation() -> None:
    interaction = query_presentation.scheduling_query_interaction(
        {
            "status": "ok",
            "intent": "route_adjustment_preview",
            "request": {"filters": {"order": "WO202606190001", "part": "P1"}},
            "rows": [
                {
                    "operation_name": "CNC精加工",
                    "after_resource": "CNC09",
                }
            ],
        }
    )

    assert interaction is not None
    assert interaction["actionType"] == "scheduling.route_adjustment.apply"
    assert interaction["riskLevel"] == "high"
    assert interaction["values"]["targetResource"] == "CNC09"
    assert interaction["values"]["idempotencyKey"].startswith("scheduling:route:")


def test_scheduling_query_row_translates_operation_status_and_duration() -> None:
    row = query_presentation.scheduling_query_row(
        "part_operations",
        {
            "order": "WO202606190001",
            "sequence": 2,
            "name": "CNC钻孔",
            "duration_display": "0.65h",
            "resource": "CNC07",
            "business_status": "pending",
        },
    )

    assert row == {
        "order": "WO202606190001",
        "sequence": 2,
        "operation": "CNC钻孔",
        "type": "-",
        "hours": "0.65h",
        "resource": "CNC07",
        "status": "待排产",
    }
