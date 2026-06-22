from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from typing import Any, get_args
from uuid import UUID

from backend.app.modules.procurement import handlers as procurement_handlers
from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    ProcurementEventDispatcher,
    ProcurementEventType,
    procurement_order_published_event,
    supplier_order_accepted_event,
    supplier_order_shipment_recorded_event,
)
from backend.app.modules.procurement.handlers import (
    build_procurement_event_dispatcher,
    supplier_sessions,
    supplier_tasks,
    warehouse_notifications,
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


def test_default_procurement_dispatcher_skips_failed_handler_registration(monkeypatch: Any) -> None:
    real_import_module = procurement_handlers.import_module

    def flaky_import_module(module_name: str) -> Any:
        if module_name.endswith(".buyer_notifications"):
            raise RuntimeError("buyer notifications unavailable")
        return real_import_module(module_name)

    monkeypatch.setattr(procurement_handlers, "import_module", flaky_import_module)

    dispatcher = procurement_handlers.build_procurement_event_dispatcher(
        event_logger=logging.getLogger("test.procurement.registration"),
    )

    order_published_modules = {
        getattr(handler, "__module__", "")
        for handler in dispatcher.handlers_for("ProcurementOrderPublished")
    }
    quote_modules = {
        getattr(handler, "__module__", "")
        for handler in dispatcher.handlers_for("SupplierQuoteSubmitted")
    }

    assert (
        "backend.app.modules.procurement.handlers.buyer_notifications"
        not in order_published_modules
    )
    assert "backend.app.modules.procurement.handlers.supplier_sessions" in order_published_modules
    assert "backend.app.modules.procurement.handlers.trace_projection" in order_published_modules
    assert "backend.app.modules.procurement.handlers.supplier_tasks" in quote_modules


def test_default_procurement_dispatcher_registers_trace_handler_for_all_events() -> None:
    dispatcher = build_procurement_event_dispatcher()

    for event_type in get_args(ProcurementEventType):
        handler_modules = {
            getattr(handler, "__module__", "")
            for handler in dispatcher.handlers_for(event_type)
        }
        assert "backend.app.modules.procurement.handlers.trace_projection" in handler_modules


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


def test_default_procurement_dispatcher_registers_warehouse_shipment_handler() -> None:
    dispatcher = build_procurement_event_dispatcher()

    handler_modules = {
        getattr(handler, "__module__", "")
        for handler in dispatcher.handlers_for("SupplierShipmentRecorded")
    }

    assert "backend.app.modules.procurement.handlers.warehouse_notifications" in handler_modules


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


def test_supplier_shipment_event_notifies_warehouse_resident() -> None:
    warehouse_user_id = UUID("33333333-3333-3333-3333-333333333333")
    warehouse_session_id = UUID("44444444-4444-4444-4444-444444444444")

    class _FakeSessionState:
        def __init__(self) -> None:
            self.resident = SimpleNamespace(
                id=warehouse_session_id,
                state={"warehouse_arrival_notifications": [], "messages": []},
            )
            self.patch_calls: list[tuple[UUID, dict[str, Any]]] = []

        async def ensure_role_resident_identity(self, role_key: str) -> Any:
            assert role_key == "warehouse_user"
            return SimpleNamespace(id=warehouse_user_id)

        async def ensure_role_resident_session(
            self,
            *,
            role_key: str,
            user_id: UUID,
            title: str,
            welcome: str,
            extra_state: dict[str, Any],
        ) -> Any:
            assert role_key == "warehouse_user"
            assert user_id == warehouse_user_id
            assert title == "仓库人员常驻会话"
            self.resident.state = {**extra_state, **self.resident.state}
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
        "SupplierShipmentRecorded",
        warehouse_notifications.handle_supplier_shipment_recorded,
    )
    event = supplier_order_shipment_recorded_event(
        {
            "id": "assignment-1",
            "supplierName": "供应商A",
            "payload": {"orderNo": "PO-001"},
        },
        shipment_payload={
            "detailList": [{"deliveryQty": "2"}, {"deliveryQty": "3.5"}],
            "logisticsNo": "CAR-001",
            "expectedArrivalTime": "2026-06-20 10:00:00",
            "receiveSiteName": "一号仓",
        },
        erp_result={"deliveryNo": "DN-001"},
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
    notification = patched["warehouse_arrival_notifications"][0]
    assert notification["purchaseOrderNo"] == "PO-001"
    assert notification["deliveryNo"] == "DN-001"
    assert notification["quantity"] == 5.5
    assert "到货提醒：供应商A 已登记发货 PO-001" in patched["messages"][-1]["content"]
    assert [event.type for event in event_store.events] == [
        "message.assistant.created",
        "workflow.warehouse.arrival_pending",
    ]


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


def test_supplier_task_projection_event_selects_lifecycle_event_type() -> None:
    cases = [
        ("published", "ProcurementOrderPublished"),
        ("quoted", "SupplierQuoteSubmitted"),
        ("submitted_to_erp", "SupplierQuoteSubmitted"),
        ("accepted", "SupplierOrderAccepted"),
        ("rejected", "SupplierOrderRejected"),
        ("timeout_pending_backend_decision", "SupplierReplyTimedOut"),
        ("exception_reported", "SupplierExceptionReported"),
    ]

    for status, event_type in cases:
        event = supplier_tasks.supplier_task_projection_event(
            {"id": f"assignment-{status}", "status": status}
        )
        assert event.event_type == event_type
        assert event.source == "service.procurement_orders"

    shipment_event = supplier_tasks.supplier_task_projection_event(
        {
            "id": "assignment-shipment",
            "status": "delivery_created",
            "payload": {"lastShipment": {"deliveryNo": "DN-001"}},
        }
    )
    assert shipment_event.event_type == "SupplierShipmentRecorded"
    assert shipment_event.payload["shipment"] == {"deliveryNo": "DN-001"}
