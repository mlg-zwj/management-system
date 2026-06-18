from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from typing import Any
from uuid import UUID

from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
    procurement_order_published_event,
    supplier_order_accepted_event,
)
from backend.app.modules.procurement.handlers import (
    build_procurement_event_dispatcher,
    supplier_sessions,
)


def test_procurement_event_dispatcher_continues_after_handler_failure() -> None:
    calls: list[str] = []

    async def failing_handler(event: Any, context: Any) -> None:
        _ = event, context
        raise RuntimeError("handler failed")

    async def succeeding_handler(event: Any, context: Any) -> None:
        _ = context
        calls.append(event.correlation_id)

    dispatcher = ProcurementEventDispatcher()
    dispatcher.register("ProcurementOrderPublished", failing_handler)
    dispatcher.register("ProcurementOrderPublished", succeeding_handler)

    event = procurement_order_published_event({"id": "supplier-1", "status": "published"})
    results = asyncio.run(
        dispatcher.dispatch(
            event,
            ProcurementEventContext(logger=logging.getLogger("test.procurement.dispatcher")),
        )
    )

    assert calls == ["supplier-1"]
    assert [item.ok for item in results] == [False, True]
    assert results[0].error == "handler failed"


def test_default_procurement_dispatcher_registers_order_published_handlers() -> None:
    dispatcher = build_procurement_event_dispatcher()

    handler_modules = {
        getattr(handler, "__module__", "")
        for handler in dispatcher.handlers_for("ProcurementOrderPublished")
    }

    assert "backend.app.modules.procurement.handlers.supplier_sessions" in handler_modules
    assert "backend.app.modules.procurement.handlers.buyer_notifications" in handler_modules
    assert "backend.app.modules.procurement.handlers.supplier_tasks" in handler_modules
    assert "backend.app.modules.procurement.handlers.erp_callbacks" in handler_modules


def test_default_procurement_dispatcher_registers_buyer_notification_handlers() -> None:
    dispatcher = build_procurement_event_dispatcher()

    expected = {
        "SupplierQuoteSubmitted": "buyer_notifications",
        "SupplierOrderAccepted": "buyer_notifications",
        "SupplierOrderRejected": "buyer_notifications",
        "SupplierShipmentRecorded": "buyer_notifications",
        "SupplierExceptionReported": "buyer_notifications",
    }

    for event_type, module_name in expected.items():
        handler_modules = {
            getattr(handler, "__module__", "")
            for handler in dispatcher.handlers_for(event_type)
        }
        assert any(item.endswith(module_name) for item in handler_modules), event_type


def test_default_procurement_dispatcher_registers_supplier_session_status_handlers() -> None:
    dispatcher = build_procurement_event_dispatcher()

    expected = {
        "SupplierQuoteSubmitted",
        "SupplierOrderAccepted",
        "SupplierOrderRejected",
        "SupplierShipmentRecorded",
        "SupplierExceptionReported",
    }

    for event_type in expected:
        handler_modules = {
            getattr(handler, "__module__", "")
            for handler in dispatcher.handlers_for(event_type)
        }
        assert "backend.app.modules.procurement.handlers.supplier_sessions" in handler_modules


def test_supplier_status_event_syncs_supplier_resident_session() -> None:
    supplier_user_id = UUID("11111111-1111-1111-1111-111111111111")
    resident_session_id = UUID("22222222-2222-2222-2222-222222222222")

    class _FakeSessionState:
        def __init__(self) -> None:
            self.resident = SimpleNamespace(
                id=resident_session_id,
                state={
                    "supplier_orders": [{"id": "assignment-1", "status": "published"}],
                    "messages": [],
                },
            )
            self.patch_calls: list[tuple[UUID, dict[str, Any]]] = []

        async def ensure_auth_user_identity(self, user_id: UUID) -> Any:
            assert user_id == supplier_user_id
            return SimpleNamespace(id=user_id)

        async def ensure_supplier_resident_session(self, user_id: UUID) -> Any:
            assert user_id == supplier_user_id
            return self.resident

        async def patch_state(self, session_id: UUID, patch: dict[str, Any]) -> None:
            self.patch_calls.append((session_id, patch))
            self.resident.state.update(patch)

    class _FakeEventStore:
        def __init__(self) -> None:
            self.events: list[Any] = []

        async def publish(self, event: Any) -> None:
            self.events.append(event)

    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    dispatcher = ProcurementEventDispatcher()
    dispatcher.register(
        "SupplierOrderAccepted",
        supplier_sessions.handle_supplier_order_changed,
    )
    event = supplier_order_accepted_event(
        {
            "id": "assignment-1",
            "status": "accepted",
            "supplierName": "供应商A",
            "reply": {"deliveryDays": 5},
            "payload": {"orderNo": "PO-001"},
        },
        actor={"residentUserId": str(supplier_user_id)},
    )

    asyncio.run(
        dispatcher.dispatch(
            event,
            ProcurementEventContext(
                session_state=session_state,
                event_store=event_store,
            ),
        )
    )

    assert len(session_state.patch_calls) == 1
    patched = session_state.patch_calls[0][1]
    assert patched["supplier_orders"][0]["status"] == "accepted"
    assert "供应商A 已接单：PO-001" in patched["messages"][-1]["content"]
    assert [event.type for event in event_store.events] == ["message.assistant.created"]


def test_order_published_event_projects_supplier_task() -> None:
    class _FakeAgentTasks:
        def __init__(self) -> None:
            self.calls: list[tuple[Any, str]] = []

        async def upsert_task_by_source(self, body: Any, event_type: str = "upserted") -> None:
            self.calls.append((body, event_type))

    agent_tasks = _FakeAgentTasks()
    dispatcher = build_procurement_event_dispatcher()
    event = procurement_order_published_event(
        {
            "id": "supplier-assignment-1",
            "status": "published",
            "supplierName": "供应商A",
            "payload": {
                "requestKey": "REQ-001",
                "orderNo": "PO-001",
                "requiresPrice": False,
            },
            "order": {
                "id": "purchase-order-1",
                "orderNo": "PO-001",
            },
        }
    )

    asyncio.run(
        dispatcher.dispatch(
            event,
            ProcurementEventContext(agent_tasks=agent_tasks),
        )
    )

    assert len(agent_tasks.calls) == 1
    task, event_type = agent_tasks.calls[0]
    assert event_type == "procurement.event.projected"
    assert task.domain == "procurement"
    assert task.task_type == "supplier_order_response"
    assert task.source_biz_id == "supplier-assignment-1"
    assert task.role_key == "supplier"
