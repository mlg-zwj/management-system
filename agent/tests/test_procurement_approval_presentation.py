from __future__ import annotations

from backend.app.modules.procurement.adapters import (
    approval_presentation,
    approval_presentation_widgets,
)


def test_current_design_approval_rows_exclude_advanced_stages() -> None:
    rows = approval_presentation.current_approval_rows(
        "design_manager_approval",
        [
            {"requestId": 1, "approvalStatus": "design_pending"},
            {"requestId": 2, "statusLabel": "拆单分组"},
            {"requestId": 3, "canDesignApprove": False},
            {"requestId": 4, "canDesignApprove": True},
            {"requestId": 5, "approvalStatus": "pending"},
        ],
    )

    assert [row["requestId"] for row in rows] == [1, 4]


def test_approval_detail_widget_keeps_material_identity_fields() -> None:
    widget = approval_presentation_widgets.approval_detail_widget(
        "design_manager_approval",
        {
            "request": {"requestNo": "PR20260610111714"},
            "items": [
                {
                    "material_no": "MAT-001",
                    "item_name": "下模板",
                    "material_mark": "45#",
                    "drawing_flag": "有图",
                    "drawing_preview_url": "/design/upload/standard-drawing-preview?fileName=MAT-001.png",
                    "spec_raw": "706.526L*705.79W*70.46T",
                    "qty": 1,
                }
            ],
        },
    )

    section = widget["sections"][0]
    assert [column["key"] for column in section["columns"]] == [
        "seq",
        "materialNo",
        "materialName",
        "imageStatus",
        "specification",
        "quantity",
        "idleDecision",
        "statusLabel",
    ]
    assert section["rows"][0]["materialNo"] == "MAT-001"
    assert section["rows"][0]["materialName"] == "下模板"
    assert section["rows"][0]["imageStatus"] == "有图"
    assert section["rows"][0]["imagePreviewUrl"] == "/design/upload/standard-drawing-preview?fileName=MAT-001.png"


def test_approval_detail_widget_includes_workflow_nodes_without_duplicate_context_keys() -> None:
    widget = approval_presentation_widgets.approval_detail_widget(
        "design_manager_approval",
        {
            "request": {"requestNo": "PR20260622090031"},
            "nodes": [
                {
                    "nodeName": "设计主管审批",
                    "status": "pending",
                    "pendingUsers": [{"nickName": "设计主管"}],
                },
                {
                    "nodeName": "采购主管审批",
                    "status": "waiting",
                    "approverUsers": [{"nickName": "采购主管"}],
                },
            ],
            "details": [{"materialName": "内导柱", "quantity": 8}],
        },
    )

    assert "approvalContextCards" in widget
    assert "businessCards" not in widget
    workflow_section = widget["sections"][0]
    assert workflow_section["title"] == "审批流程"
    assert workflow_section["rows"][0]["nodeName"] == "设计主管审批"
    assert workflow_section["rows"][0]["statusLabel"] == "待审批"
    assert workflow_section["rows"][0]["approvers"] == "设计主管"
    assert widget["sections"][1]["title"] == "物料明细"


def test_approval_detail_widget_prepends_submit_record_to_workflow() -> None:
    widget = approval_presentation_widgets.approval_detail_widget(
        "design_manager_approval",
        {
            "request": {"requestNo": "PR20260622090031"},
            "records": [
                {
                    "nodeName": "发起",
                    "approverName": "超级管理员",
                    "action": "submit",
                    "comment": "设计上传提交",
                    "actionTime": "2026-06-22 09:00",
                }
            ],
            "nodes": [
                {
                    "nodeName": "设计主管审批",
                    "status": "pending",
                    "pendingUsers": [{"nickName": "设计主管"}],
                }
            ],
        },
    )

    rows = widget["sections"][0]["rows"]
    assert rows[0]["nodeName"] == "设计上传提交"
    assert rows[0]["approvers"] == "超级管理员"
    assert rows[0]["actionComment"] == "设计上传提交"
    assert rows[1]["nodeName"] == "设计主管审批"


def test_purchase_approval_action_interaction_carries_task_context() -> None:
    interaction = approval_presentation.approval_action_interaction(
        "purchase_manager_approval",
        {
            "request": {"requestId": 201, "requestNo": "PR201"},
            "task": {"taskId": "task-201", "sourceMode": "workflow"},
        },
        {},
    )

    assert interaction["actionType"] == "procurement.approval.action"
    assert interaction["values"] == {
        "action": "approve",
        "requestId": 201,
        "comment": "同意",
        "taskId": "task-201",
        "sourceMode": "workflow",
    }


def test_approval_list_interaction_serializes_open_detail_options() -> None:
    interaction = approval_presentation.approval_list_interaction(
        "purchase_manager_approval",
        [{"requestId": 201, "requestNo": "PR201", "taskId": "task-201"}],
    )

    assert interaction is not None
    assert interaction["actionType"] == "procurement.approval.detail.open"
    assert interaction["options"][0]["label"] == "PR201"
    assert '"requestId": 201' in interaction["options"][0]["value"]


def test_approval_list_message_reports_loaded_todo_count() -> None:
    assert (
        approval_presentation.approval_list_message(
            "purchase_manager_approval",
            [{"requestId": 201}],
        )
        == "已读取到 1 条采购主管审批待办。"
    )
    assert (
        approval_presentation.approval_list_message(
            "design_manager_approval",
            [],
        )
        == "当前没有待处理的设计主管审批待办。"
    )
