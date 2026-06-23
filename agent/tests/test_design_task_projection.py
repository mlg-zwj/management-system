from __future__ import annotations

from backend.app.modules.procurement.adapters import design_task_projection


def test_design_import_issue_tasks_project_to_material_and_design_roles() -> None:
    state = {
        "fileName": "M250238-P4.xlsx",
        "parseSessionId": "parse-1",
        "sheetType": "steel",
        "parseResult": {"moldCode": "M250238-P4"},
        "missingItems": [{"material": "SKH-51", "type": "density"}],
        "errors": ["missing density: SKH-51"],
        "warnings": ["duplicate upload"],
        "importStatus": "needs_fix",
    }

    tasks = design_task_projection.design_import_issue_tasks(state)
    compatibility_task = design_task_projection.design_import_issue_task(state)

    assert [task.role_key for task in tasks] == ["material_user", "design_user"]
    assert compatibility_task is not None
    assert compatibility_task.role_key == "design_user"
    assert compatibility_task.domain == "design"
    assert compatibility_task.task_type == "design_material_maintenance"
    assert compatibility_task.status == "pending"
    assert compatibility_task.source_biz_type == "design_import_parse"
    assert compatibility_task.source_biz_id == "parse-1"
    assert compatibility_task.payload["moldCode"] == "M250238-P4"
    assert compatibility_task.payload["missingItems"] == [{"material": "SKH-51", "type": "density"}]
    assert compatibility_task.payload["erpRoute"] == "/design/upload/index"

    material_task = tasks[0]
    assert material_task.role_key == "material_user"
    assert material_task.priority == 80
    assert material_task.correlation_id == "design-import-material:parse-1"


def test_design_import_issue_tasks_skip_clean_parse_state() -> None:
    state = {
        "fileName": "M250238-P4.xlsx",
        "parseSessionId": "parse-1",
        "missingItems": [],
        "errors": [],
    }

    assert design_task_projection.design_import_issue_task(state) is None
    assert design_task_projection.design_import_issue_tasks(state) == []


def test_design_import_issue_resolved_tasks_close_both_roles() -> None:
    state = {
        "fileName": "M250238-P4.xlsx",
        "parseSessionId": "parse-1",
        "requestId": 18,
        "requestNo": "PR202606230001",
        "importStatus": "imported",
    }

    tasks = design_task_projection.design_import_issue_resolved_tasks(state)
    compatibility_task = design_task_projection.design_import_issue_resolved_task(state)

    assert [task.role_key for task in tasks] == ["material_user", "design_user"]
    assert compatibility_task is not None
    assert compatibility_task.role_key == "design_user"
    assert compatibility_task.task_type == "design_material_maintenance"
    assert compatibility_task.source_biz_id == "parse-1"
    assert compatibility_task.status == "done"
    assert compatibility_task.payload["requestNo"] == "PR202606230001"
    assert compatibility_task.payload["erpRoute"] == "/design/upload/index"
    assert tasks[0].correlation_id == "design-import-material:parse-1"


def test_design_approval_rework_task_requires_reject_action() -> None:
    assert design_task_projection.design_approval_rework_task({"action": "approve", "requestId": 18}) is None


def test_design_approval_rework_task_projects_reject_reason() -> None:
    task = design_task_projection.design_approval_rework_task(
        {
            "action": "reject",
            "requestId": 18,
            "requestNo": "PR202606230001",
            "moldNo": "M250238-P4",
            "payload": {"comment": "missing drawing"},
        }
    )

    assert task is not None
    assert task.domain == "design"
    assert task.task_type == "design_upload_rework"
    assert task.role_key == "design_user"
    assert task.status == "pending"
    assert task.source_biz_type == "design_order"
    assert task.source_biz_id == "18"
    assert task.payload["erpRoute"] == "/design/order/index?requestId=18"
    assert task.payload["erpAction"] == "resubmit_design_order"
    assert task.summary == "Rejected reason: missing drawing"
    assert task.payload["reason"] == "missing drawing"


def test_design_approval_rework_resolved_task_requires_approve_action() -> None:
    assert design_task_projection.design_approval_rework_resolved_task({"action": "reject", "requestId": 18}) is None


def test_design_approval_rework_resolved_task_closes_same_design_order() -> None:
    task = design_task_projection.design_approval_rework_resolved_task(
        {
            "action": "approve",
            "requestId": 18,
            "requestNo": "PR202606230001",
            "moldNo": "M250238-P4",
        }
    )

    assert task is not None
    assert task.domain == "design"
    assert task.task_type == "design_upload_rework"
    assert task.role_key == "design_user"
    assert task.status == "done"
    assert task.source_biz_type == "design_order"
    assert task.source_biz_id == "18"
    assert task.summary == "Design approval passed; rework task is closed."
    assert task.correlation_id == "design-rework:18"
    assert task.payload["erpRoute"] == "/design/order/index?requestId=18"
