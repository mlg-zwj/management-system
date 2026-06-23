from __future__ import annotations

from typing import Any

import pytest

from backend.app.workflow.approval.client import (
    ApprovalWorkflowApiClient,
    workflow_progress_detail,
)
from backend.app.agent.skills.approval_detail_enrichment import (
    enrich_workflow_detail_with_business_detail,
)


def test_workflow_todos_filter_design_and_purchase_nodes(monkeypatch: Any) -> None:
    progresses = {
        501: {
            "instance": {
                "id": 501,
                "processCode": "design_new_model_approval",
                "businessType": "design_order",
                "businessId": 101,
                "businessNo": "PR101",
                "title": "M250238-P4 设计新模审批",
            },
            "nodes": [
                {
                    "nodeId": 21,
                    "nodeCode": "DESIGN_MANAGER_APPROVAL",
                    "nodeName": "设计主管审批",
                    "status": "pending",
                    "pendingUsers": [{"taskId": 9001, "userName": "设计主管"}],
                }
            ],
            "pendingTasks": [{"id": 9001, "nodeName": "设计主管审批"}],
        },
        502: {
            "instance": {
                "id": 502,
                "processCode": "design_new_model_approval",
                "businessType": "design_order",
                "businessId": 102,
                "businessNo": "PR102",
            },
            "nodes": [
                {
                    "nodeId": 22,
                    "nodeCode": "PURCHASE_MANAGER_APPROVAL",
                    "nodeName": "采购主管审批",
                    "status": "pending",
                    "pendingUsers": [{"taskId": 9002, "userName": "采购主管"}],
                }
            ],
            "pendingTasks": [{"id": 9002, "nodeName": "采购主管审批"}],
        },
        503: {
            "instance": {
                "id": 503,
                "processCode": "purchase_request_approval",
                "businessType": "purchase_request",
                "businessId": 103,
                "businessNo": "PR103",
            },
            "nodes": [],
            "pendingTasks": [{"id": 9003, "nodeName": "采购主管审批"}],
        },
    }

    def fake_list_my_todos(self: ApprovalWorkflowApiClient, **params: Any) -> dict[str, Any]:
        assert params["businessType"] == "design_order"
        return {
            "rows": [
                {"id": 9001, "instanceId": 501, "businessType": "design_order"},
                {"id": 9002, "instanceId": 502, "businessType": "design_order"},
                {"id": 9003, "instanceId": 503, "businessType": "purchase_request"},
            ],
            "total": 3,
        }

    monkeypatch.setattr(ApprovalWorkflowApiClient, "list_my_todos", fake_list_my_todos)
    monkeypatch.setattr(
        ApprovalWorkflowApiClient,
        "get_instance_progress",
        lambda self, instance_id: progresses[instance_id],
    )

    client = ApprovalWorkflowApiClient("http://erp.local", token="token")

    design_rows = client.list_design_order_approval_todos(profile="design_manager_approval")[
        "rows"
    ]
    purchase_rows = client.list_design_order_approval_todos(profile="purchase_manager_approval")[
        "rows"
    ]

    assert [row["requestId"] for row in design_rows] == [101]
    assert design_rows[0]["taskId"] == 9001
    assert design_rows[0]["sourceMode"] == "workflow"
    assert [row["requestId"] for row in purchase_rows] == [102]
    assert purchase_rows[0]["processCode"] == "design_new_model_approval"


def test_workflow_progress_detail_exposes_request_and_task_context() -> None:
    detail = workflow_progress_detail(
        {
            "instance": {
                "id": 501,
                "processCode": "design_modify_model_approval",
                "businessType": "design_order",
                "businessId": 101,
                "businessNo": "PR101",
                "title": "M250238-P4 设计修改模审批",
                "currentNodeName": "采购主管审批",
            },
            "pendingTasks": [{"id": 9002, "nodeName": "采购主管审批"}],
            "nodes": [],
            "records": [],
        }
    )

    assert detail["request"]["requestId"] == 101
    assert detail["request"]["processCode"] == "design_modify_model_approval"
    assert detail["task"]["taskId"] == 9002
    assert detail["task"]["sourceMode"] == "workflow"
    assert detail["sourceMode"] == "workflow"


def test_workflow_detail_enrichment_keeps_nodes_and_adds_material_rows() -> None:
    detail = enrich_workflow_detail_with_business_detail(
        {
            "request": {"requestId": 101, "requestNo": "PR101"},
            "task": {"taskId": 9001, "sourceMode": "workflow"},
            "nodes": [{"nodeName": "设计主管审批", "status": "pending"}],
        },
        {
            "items": [
                {
                    "id": 301,
                    "materialName": "内导柱",
                    "quantity": 8,
                    "scrapMatchCandidates": [{"id": 11, "scrapNo": "IDLE-11"}],
                }
            ],
        },
    )

    assert detail["request"]["requestId"] == 101
    assert detail["task"]["taskId"] == 9001
    assert detail["nodes"][0]["nodeName"] == "设计主管审批"
    assert detail["details"][0]["id"] == 301
    assert detail["details"][0]["scrapMatchCandidates"][0]["scrapNo"] == "IDLE-11"


def test_workflow_task_action_uses_generic_task_endpoints(monkeypatch: Any) -> None:
    calls: list[dict[str, Any]] = []

    def fake_request(self: ApprovalWorkflowApiClient, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        calls.append({"method": method, "path": path, **kwargs})
        return {"ok": True}

    monkeypatch.setattr(ApprovalWorkflowApiClient, "_request", fake_request)

    client = ApprovalWorkflowApiClient("http://erp.local", token="token")
    assert client.approve_task(9001, {"comment": "同意", "idempotencyKey": "idem-1"}) == {
        "ok": True
    }
    assert client.reject_task(9002, {"comment": "不同意"}) == {"ok": True}

    assert calls[0]["method"] == "POST"
    assert calls[0]["path"] == "/workflow/tasks/9001/approve"
    assert calls[0]["json"] == {"taskId": 9001, "action": "approve", "comment": "同意"}
    assert calls[1]["path"] == "/workflow/tasks/9002/reject"
    assert calls[1]["json"] == {"taskId": 9002, "action": "reject", "comment": "不同意"}


def test_workflow_reject_task_requires_explicit_comment_or_reason(monkeypatch: Any) -> None:
    calls: list[dict[str, Any]] = []

    def fake_request(self: ApprovalWorkflowApiClient, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        calls.append({"method": method, "path": path, **kwargs})
        return {"ok": True}

    monkeypatch.setattr(ApprovalWorkflowApiClient, "_request", fake_request)

    client = ApprovalWorkflowApiClient("http://erp.local", token="token")
    assert client.reject_task(9002, {"comment": "  ", "reason": "图纸资料不完整"}) == {"ok": True}
    with pytest.raises(ValueError, match="明确原因"):
        client.reject_task(9003, {"comment": "", "reason": "  "})

    assert calls == [
        {
            "method": "POST",
            "path": "/workflow/tasks/9002/reject",
            "json": {"taskId": 9002, "action": "reject", "comment": "图纸资料不完整"},
            "headers": {},
        }
    ]
