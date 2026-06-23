from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.agent.skills.procurement_approval import run_procurement_approval_query
from backend.app.modules.procurement.adapters import (
    approval_presentation,
    approval_presentation_widgets,
)
from backend.app.modules.procurement.handlers import approval_entry
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.approval.client import ApprovalWorkflowApiClient
from backend.app.workflow.procurement.client import ProcurementApiClient

AGENT_ROOT = Path(__file__).resolve().parents[1]


class _FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot

    async def get_session(self, _session_id: str) -> SessionSnapshot:
        return self.snapshot

    async def patch_state(self, _session_id: str, patch: dict[str, Any]) -> SessionSnapshot:
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )
        return self.snapshot


class _FakeEventBus:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> Any:
        self.events.append(event)
        return event


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def test_purchase_approval_projection_builds_unified_agent_task_service(
    monkeypatch: Any,
) -> None:
    captured: dict[str, Any] = {}

    class _FakeBuyerWorkflow:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            captured["agent_tasks"] = kwargs.get("agent_tasks")

        async def create_from_external_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
            captured["payload"] = payload
            return {
                "task": {"id": "task-1"},
                "session": {
                    "session_id": str(uuid4()),
                    "user_id": str(uuid4()),
                    "title": "采购人员常驻会话",
                    "state": {},
                },
            }

    async def fake_projection(**kwargs: Any) -> dict[str, Any]:
        return await kwargs["create_from_external_payload"]({"requestNo": "PR201"})

    async def fake_publish(*args: Any, **kwargs: Any) -> None:
        captured["published"] = {"args": args, "kwargs": kwargs}

    monkeypatch.setattr(approval_entry, "BuyerProcurementTaskWorkflow", _FakeBuyerWorkflow)
    monkeypatch.setattr(
        approval_entry.buyer_task_projection,
        "project_purchase_approval_to_buyer_task",
        fake_projection,
    )

    result = _run(
        approval_entry.project_purchase_approval_to_buyer_task(
            approval={"requestId": 201},
            trace_id="trace-test",
            session_state=object(),
            event_store=object(),
            publish=fake_publish,
            buyer_task_payload_from_purchase_approval=lambda approval, detail, result: {
                "requestNo": "PR201"
            },
            json_snapshot=lambda value: value,
        )
    )

    assert result["task"]["id"] == "task-1"
    assert captured["agent_tasks"].__class__.__name__ == "AgentTaskService"
    assert captured["payload"] == {"requestNo": "PR201"}


def test_design_approval_query_reads_workflow_todos_first(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_list_workflow_todos(
        self: ApprovalWorkflowApiClient,
        *,
        profile: str,
        page_num: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        captured["base_url"] = self.base_url
        captured["token"] = self.token
        captured["profile"] = profile
        captured["page_num"] = page_num
        captured["page_size"] = page_size
        return {"rows": [{"requestId": 101, "sourceMode": "workflow"}], "total": 1}

    monkeypatch.setattr(
        ApprovalWorkflowApiClient,
        "list_design_order_approval_todos",
        fake_list_workflow_todos,
    )

    result = run_procurement_approval_query(
        base_url="http://erp.local",
        token="erp-token",
        query_type="todo_list",
    )

    assert result == {"rows": [{"requestId": 101, "sourceMode": "workflow"}], "total": 1}
    assert captured["profile"] == "design_manager_approval"
    assert captured["page_num"] == 1


def test_approval_submit_refreshes_current_todo_rows(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="设计主管常驻会话",
        state={
            "roleResidentKey": "design_manager",
            "design_order_transfer": {
                "status": "detail_loaded",
                "profile": "design_manager_approval",
                "rows": [
                    {
                        "requestId": 101,
                        "requestNo": "PR101",
                        "approvalStatus": "design_pending",
                        "canDesignApprove": True,
                    },
                    {
                        "requestId": 102,
                        "requestNo": "PR102",
                        "approvalStatus": "design_pending",
                        "canDesignApprove": True,
                    },
                ],
                "detail": {"request": {"requestId": 101, "requestNo": "PR101"}},
            },
        },
    )
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus, llm=None)

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="",
            llm_timeout_seconds=60,
        ),
    )

    def fake_action(**_: Any) -> dict[str, Any]:
        return {"requestId": 101, "requestNo": "PR101", "status": "success"}

    def fake_query(**_: Any) -> dict[str, Any]:
        return {
            "rows": [
                {
                    "requestId": 101,
                    "requestNo": "PR101",
                    "approvalStatus": "design_pending",
                    "canDesignApprove": True,
                },
                {
                    "requestId": 102,
                    "requestNo": "PR102",
                    "approvalStatus": "design_pending",
                    "canDesignApprove": True,
                },
            ],
            "total": 2,
        }

    monkeypatch.setattr(
        "backend.app.modules.procurement.handlers.approval_runtime.action_runner",
        lambda profile: fake_action,
    )
    monkeypatch.setattr(
        "backend.app.modules.procurement.handlers.approval_runtime.query_runner",
        lambda profile: fake_query,
    )

    response = _run(
        service.submit_procurement_approval_action(
            snapshot=snapshot,
            payload={"requestId": 101, "action": "approve"},
            trace_id="trace-test",
            bearer_token="erp-token",
        )
    )

    refreshed = service.session_state.snapshot.state["design_order_transfer"]
    assert response.decision == "workflow.procurement.design_order_transfer.submitted"
    assert refreshed["status"] == "listed"
    assert refreshed["rows"] == [
        {
            "requestId": 102,
            "requestNo": "PR102",
            "approvalStatus": "design_pending",
            "canDesignApprove": True,
        }
    ]
    assert refreshed["latestAction"]["requestId"] == 101
    submitted_event = next(
        event for event in event_bus.events
        if event.type == "workflow.procurement.design_order_transfer.submitted"
    )
    assert submitted_event.payload["approvalState"]["rows"] == [
        {
            "requestId": 102,
            "requestNo": "PR102",
            "approvalStatus": "design_pending",
            "canDesignApprove": True,
        }
    ]
    json.dumps(submitted_event.payload)
    json.dumps(service.session_state.snapshot.state)


def test_purchase_manager_submit_stores_buyer_projection_without_cycles(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购主管AI对话",
        state={
            "roleResidentKey": "purchase_manager",
            "purchase_manager_approval": {
                "status": "detail_loaded",
                "profile": "purchase_manager_approval",
                "rows": [
                    {
                        "requestId": 201,
                        "requestNo": "PR201",
                        "taskId": "task-201",
                        "sourceMode": "workflow",
                    },
                    {
                        "requestId": 202,
                        "requestNo": "PR202",
                        "taskId": "task-202",
                        "sourceMode": "workflow",
                    },
                ],
                "detail": {
                    "request": {"requestId": 201, "requestNo": "PR201"},
                    "task": {"taskId": "task-201", "sourceMode": "workflow"},
                },
            },
        },
    )
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus, llm=None)

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="",
            llm_timeout_seconds=60,
        ),
    )

    def fake_action(**_: Any) -> dict[str, Any]:
        return {"requestId": 201, "requestNo": "PR201", "status": "success"}

    def fake_query(**_: Any) -> dict[str, Any]:
        return {
            "rows": [
                {
                    "requestId": 201,
                    "requestNo": "PR201",
                    "taskId": "task-201",
                    "sourceMode": "workflow",
                },
                {
                    "requestId": 202,
                    "requestNo": "PR202",
                    "taskId": "task-202",
                    "sourceMode": "workflow",
                },
            ],
            "total": 2,
        }

    def fake_split_detail(self: ProcurementApiClient, request_id: int) -> dict[str, Any]:
        return {
            "requestId": request_id,
            "requestNo": "PR201",
            "pendingDetails": [{"requestDetailId": 11, "materialName": "下垫脚"}],
            "groups": [{"groupKey": "mold-base", "categoryName": "模架", "detailIds": [11]}],
        }

    buyer_session_id = str(uuid4())
    projected_approval: dict[str, Any] = {}

    async def fake_project(
        self: AgentService,
        *,
        approval: dict[str, Any],
        trace_id: str,
    ) -> dict[str, Any]:
        projected_approval.update(approval)
        task = {
            "id": "buyer-task-201",
            "status": "draft",
            "requestNo": "PR201",
            "erpPayload": {"approvalResult": approval},
        }
        return {
            "task": task,
            "session": {
                "session_id": buyer_session_id,
                "user_id": str(uuid4()),
                "title": "采购人员常驻会话",
                "state": {"tasks": [task]},
            },
        }

    monkeypatch.setattr(
        "backend.app.modules.procurement.handlers.approval_runtime.action_runner",
        lambda profile: fake_action,
    )
    monkeypatch.setattr(
        "backend.app.modules.procurement.handlers.approval_runtime.query_runner",
        lambda profile: fake_query,
    )
    monkeypatch.setattr(AgentService, "_project_purchase_approval_to_buyer_task", fake_project)
    monkeypatch.setattr(ProcurementApiClient, "get_split_detail", fake_split_detail)

    response = _run(
        service.submit_procurement_approval_action(
            snapshot=snapshot,
            payload={"requestId": 201, "action": "approve"},
            trace_id="trace-test",
            bearer_token="erp-token",
        )
    )

    refreshed = service.session_state.snapshot.state["purchase_manager_approval"]
    assert response.decision == "workflow.procurement.purchase_approval.submitted"
    assert refreshed["rows"] == [
        {
            "requestId": 202,
            "requestNo": "PR202",
            "taskId": "task-202",
            "sourceMode": "workflow",
        }
    ]
    assert refreshed["latestAction"]["requestNo"] == "PR201"
    assert projected_approval["splitDetail"]["groups"][0]["categoryName"] == "模架"
    assert refreshed["latestAction"]["buyerProjection"] == {
        "task": {
            "id": "buyer-task-201",
            "status": "draft",
            "orderNo": None,
            "requestNo": "PR201",
            "externalRequestId": None,
        },
        "session": {"sessionId": buyer_session_id, "title": "采购人员常驻会话"},
    }
    assert "state" not in refreshed["latestAction"]["buyerProjection"]["session"]
    submitted_event = next(
        event for event in event_bus.events
        if event.type == "workflow.procurement.purchase_approval.submitted"
    )
    json.dumps(submitted_event.payload)
    json.dumps(service.session_state.snapshot.state)


def test_design_manager_current_rows_exclude_already_advanced_orders() -> None:
    rows = approval_presentation.current_approval_rows(
        "design_manager_approval",
        [
            {
                "requestId": 1,
                "requestNo": "PR1",
                "statusLabel": "审批确认",
                "approvalStatus": "design_pending",
            },
            {"requestId": 2, "requestNo": "PR2", "statusLabel": "拆单分组"},
            {"requestId": 3, "requestNo": "PR3", "statusLabel": "收货验收"},
            {"requestId": 4, "requestNo": "PR4", "statusLabel": "完工入库"},
            {"requestId": 5, "requestNo": "PR5", "canDesignApprove": False},
            {"requestId": 6, "requestNo": "PR6", "canDesignApprove": True},
            {"requestId": 7, "requestNo": "PR7"},
            {
                "requestId": 8,
                "requestNo": "PR8",
                "statusLabel": "审批确认",
                "approvalStatus": "pending",
            },
            {"requestId": 9, "requestNo": "PR9", "statusLabel": "审批确认"},
        ],
    )

    assert [row["requestId"] for row in rows] == [1, 6]


def test_design_approval_detail_widget_keeps_material_identity_fields() -> None:
    widget = approval_presentation_widgets.approval_detail_widget(
        "design_manager_approval",
        {
            "request": {"requestNo": "PR20260610111714"},
            "items": [
                {
                    "material_no": "MAT-001",
                    "item_name": "下模板",
                    "material_mark": "45#",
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
        "materialMark",
        "specification",
        "quantity",
        "idleDecision",
        "statusLabel",
    ]
    assert section["rows"][0] == {
        "material_no": "MAT-001",
        "item_name": "下模板",
        "material_mark": "45#",
        "spec_raw": "706.526L*705.79W*70.46T",
        "qty": 1,
        "materialNo": "MAT-001",
        "materialName": "下模板",
        "materialMark": "45#",
        "specification": "706.526L*705.79W*70.46T",
        "quantity": 1,
        "seq": "-",
        "idleDecision": "-",
        "statusLabel": "-",
        "supplierName": "-",
    }


def test_frontend_approval_api_uses_agent_proxy() -> None:
    source = (AGENT_ROOT / "frontend" / "src" / "lib" / "api.ts").read_text(encoding="utf-8")
    transport_source = (AGENT_ROOT / "frontend" / "src" / "lib" / "apiTransport.ts").read_text(encoding="utf-8")

    assert 'path.startsWith("/api/") ? path.slice("/api".length) : path' in transport_source
    assert "agentProxyPath" in source
    for function_name in [
        "bootstrapProcurementApproval",
        "openProcurementApprovalDetail",
        "submitProcurementApprovalAction",
    ]:
        start = source.index(f"export async function {function_name}")
        block = source[start: source.index("\n}\n", start) + 3]
        assert "proxy: true" in block
        assert "fetchErrorMessage" in block


def test_frontend_approval_reject_requires_explicit_comment() -> None:
    source = (
        AGENT_ROOT
        / "frontend"
        / "src"
        / "modules"
        / "procurement"
        / "approval"
        / "ProcurementApprovalConversation.tsx"
    ).read_text(encoding="utf-8")

    assert 'setValidationError("驳回必须填写明确原因。")' in source
    assert 'comment: normalizedComment || "同意"' in source
    assert 'comment: normalizedComment || "驳回"' not in source
    assert 'label === href ? "查看图纸" : label' in source
