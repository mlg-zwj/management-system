from __future__ import annotations

from backend.app.modules.scheduling.adapters import action_presentation


def test_scheduling_action_message_formats_batch_summary() -> None:
    message = action_presentation.scheduling_action_message(
        {
            "status": "ok",
            "action": "formal_schedule_batch",
            "result": {"scheduledCount": 2},
        },
        structured=True,
    )

    assert message == "批量正式排产已提交，成功 2 项，已在下方卡片展示。"


def test_scheduling_action_widgets_normalize_batch_rows() -> None:
    widgets = action_presentation.scheduling_action_widgets(
        {
            "status": "ok",
            "action": "formal_schedule_batch",
            "idempotencyKey": "schedule:batch:normalized",
            "request": {"orders": {"count": 2, "hash": "orders-hash"}},
            "rows": [
                {"order": "WO202606120001", "status": "scheduled"},
                {"order": "WO202606120002", "status": "scheduled"},
            ],
            "total": 2,
        }
    )

    widget = widgets[0]
    assert widget["type"] == "scheduling.formal.result"
    assert widget["stats"][0]["value"] == 2
    assert widget["stats"][1]["value"] == 2
    assert widget["sections"][0]["rows"] == [
        {"target": "WO202606120001", "type": "工单", "status": "scheduled"},
        {"target": "WO202606120002", "type": "工单", "status": "scheduled"},
    ]


def test_scheduling_action_widgets_cover_write_action_types() -> None:
    cases = [
        (
            {
                "status": "ok",
                "action": "formal_schedule_part",
                "idempotencyKey": "schedule:formal:1",
                "result": {"order": "WO-1", "part": "P1", "operations": [{"operation": "CNC"}]},
            },
            "scheduling.formal.result",
        ),
        (
            {
                "status": "ok",
                "action": "outsource_operation",
                "idempotencyKey": "schedule:outsource:1",
                "result": {"operation": "热处理", "supplier": "热处理A厂"},
            },
            "scheduling.outsource.result",
        ),
        (
            {
                "status": "ok",
                "action": "schedule_urgent_order",
                "idempotencyKey": "schedule:urgent:1",
                "request": {"order": "WO-URGENT"},
            },
            "scheduling.urgent.result",
        ),
        (
            {
                "status": "ok",
                "action": "create_exception",
                "idempotencyKey": "schedule:exception:1",
                "request": {"machine": "CNC04", "reason": "故障"},
            },
            "scheduling.exception.result",
        ),
        (
            {
                "status": "ok",
                "action": "apply_route_adjustment",
                "idempotencyKey": "schedule:route:1",
                "request": {"operation": "CNC", "targetResource": "CNC09"},
            },
            "scheduling.route_adjustment.result",
        ),
        (
            {
                "status": "ok",
                "action": "move_gantt_item",
                "idempotencyKey": "schedule:gantt:1",
                "request": {"ganttItemId": "G-1", "targetStart": "2026-06-19 10:00"},
            },
            "scheduling.gantt.result",
        ),
    ]

    for result, expected_type in cases:
        assert action_presentation.scheduling_action_widgets(result)[0]["type"] == expected_type


def test_scheduling_action_result_widget_uses_raw_fallback_and_error_reason() -> None:
    widget = action_presentation.scheduling_action_result_widget(
        {
            "status": "failed",
            "action": "formal_schedule_part",
            "message": "接口：/schedule；状态：500；原因：设备不可用",
            "raw": {"data": {"order": "WO-1", "success": False, "detail": {"machine": "CNC01"}}},
        }
    )

    assert widget["sections"][0]["emptyText"] == "设备不可用"
    assert widget["sections"][0]["rows"][0]["success"] == "失败"
    assert widget["sections"][0]["rows"][0]["detail"] == '{"machine": "CNC01"}'


def test_scheduling_action_error_reason_prefers_structured_errors() -> None:
    assert (
        action_presentation.scheduling_action_error_reason(
            {
                "message": "接口：/schedule；状态：500；原因：设备不可用",
                "errors": [{"error": "工单不存在"}],
            }
        )
        == "工单不存在"
    )
