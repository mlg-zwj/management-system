from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

import backend.app.agent.service as agent_service_module
from backend.app.agent.service import AgentService
from backend.app.modules.procurement.adapters.buyer_supplier_reply_notification_payloads import (
    buyer_supplier_reply_message,
    buyer_supplier_reply_notification,
)
from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    supplier_order_accepted_event,
)
from backend.app.modules.procurement.handlers.buyer_notification_sessions import (
    buyer_notification_target_user_ids,
    notify_buyer_supplier_order_for_user,
)
from backend.app.modules.procurement.handlers.buyer_notifications import (
    handle_supplier_reply_received,
)
from backend.app.modules.procurement.handlers.supplier_followup_notifications import (
    notify_supplier_followup_request,
)
from backend.app.services.session_state import SessionSnapshot


class _FakeSessionState:
    def __init__(self) -> None:
        self.owner = SimpleNamespace(id=uuid4())
        self.snapshot = SessionSnapshot(
            id=uuid4(),
            user_id=self.owner.id,
            title="采购员常驻会话",
            state={
                "status": "buyer_resident_idle",
                "messages": [],
                "buyer_supplier_reply_notifications": [],
            },
        )
        self.order_snapshot: SessionSnapshot | None = None

    async def ensure_role_resident_identity(self, role_key: str) -> Any:
        assert role_key == "purchase_user"
        return self.owner

    async def ensure_auth_user_identity(self, auth_user_id: Any) -> Any:
        assert auth_user_id == self.owner.id
        return self.owner

    async def ensure_buyer_resident_session(self, *, user_id: Any) -> SessionSnapshot:
        assert user_id == self.owner.id
        return self.snapshot

    async def ensure_buyer_supplier_order_session(
        self,
        *,
        user_id: Any,
        assignment: dict[str, Any],
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        assert user_id == self.owner.id
        if self.order_snapshot is None:
            self.order_snapshot = SessionSnapshot(
                id=uuid4(),
                user_id=self.owner.id,
                title=f"{assignment['supplierName']} · PO-001 跟单",
                state={
                    "status": "buyer_supplier_order_active",
                    "sessionKind": "buyer_supplier_order",
                    "orderSupplierId": assignment["id"],
                    "purchaseOrderId": assignment["purchaseOrderId"],
                    "messages": [],
                    "buyer_supplier_order_notifications": [],
                    **(extra_state or {}),
                },
            )
        return self.order_snapshot

    async def patch_state(self, _session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        if self.order_snapshot is not None and str(_session_id) == str(self.order_snapshot.id):
            self.order_snapshot = SessionSnapshot(
                id=self.order_snapshot.id,
                user_id=self.order_snapshot.user_id,
                title=self.order_snapshot.title,
                state={**self.order_snapshot.state, **patch},
            )
            return self.order_snapshot
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )
        return self.snapshot


class _FakeEventStore:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> Any:
        self.events.append(event)
        return event


class _FakeEventBus(_FakeEventStore):
    pass


class _FakeSupplierFollowupSessionState:
    def __init__(self, assignment: dict[str, Any]) -> None:
        self.user = SimpleNamespace(id=uuid4())
        self.assignment = assignment
        self.partner_lookup_ids: list[int] = []
        self.resident = SessionSnapshot(
            id=uuid4(),
            user_id=self.user.id,
            title="供应商常驻会话",
            state={
                "status": "supplier_resident_idle",
                "sessionKind": "supplier_resident",
                "erpPartnerId": "920208",
                "messages": [],
                "supplier_orders": [],
                "supplier_order_sessions": [],
            },
        )
        self.order_session = SessionSnapshot(
            id=uuid4(),
            user_id=self.user.id,
            title="采购跟单 · PO-001",
            state={
                "status": "supplier_order_followup_active",
                "sessionKind": "supplier_order_followup",
                "roleContextKey": "supplier",
                "orderSupplierId": assignment["id"],
                "purchaseOrderId": assignment["purchaseOrderId"],
                "messages": [],
            },
        )

    async def ensure_auth_user_identity(self, _auth_user_id: Any) -> Any:
        return self.user

    async def ensure_supplier_resident_session(self, *, user_id: Any) -> SessionSnapshot:
        assert user_id == self.user.id
        return self.resident

    async def find_supplier_resident_sessions_by_partner_id(
        self,
        partner_id: int,
    ) -> list[SessionSnapshot]:
        self.partner_lookup_ids.append(partner_id)
        return [self.resident]

    async def ensure_supplier_order_followup_session(
        self,
        *,
        user_id: Any,
        assignment: dict[str, Any],
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        assert user_id == self.user.id
        assert assignment["id"] == self.assignment["id"]
        self.order_session = SessionSnapshot(
            id=self.order_session.id,
            user_id=self.order_session.user_id,
            title=self.order_session.title,
            state={
                **self.order_session.state,
                **(extra_state or {}),
                "supplierOrder": assignment,
            },
        )
        return self.order_session

    async def patch_state(self, session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        if str(session_id) == str(self.order_session.id):
            self.order_session = SessionSnapshot(
                id=self.order_session.id,
                user_id=self.order_session.user_id,
                title=self.order_session.title,
                state={**self.order_session.state, **patch},
            )
            return self.order_session
        assert str(session_id) == str(self.resident.id)
        self.resident = SessionSnapshot(
            id=self.resident.id,
            user_id=self.resident.user_id,
            title=self.resident.title,
            state={**self.resident.state, **patch},
        )
        return self.resident


def _accepted_assignment(buyer_user_id: str) -> dict[str, Any]:
    purchase_order_id = str(uuid4())
    return {
        "id": str(uuid4()),
        "purchaseOrderId": purchase_order_id,
        "supplierCode": "S-001",
        "supplierName": "测试供应商",
        "status": "accepted",
        "reply": {
            "accepted": True,
            "deliveryDate": "2026-06-20",
            "remark": "可以按期",
        },
        "repliedAt": "2026-06-12T10:00:00+08:00",
        "order": {
            "id": purchase_order_id,
            "buyerUserId": buyer_user_id,
            "orderNo": "PO-001",
            "requestNo": "REQ-001",
            "payload": {
                "orderNo": "PO-001",
                "requestNo": "REQ-001",
                "deliveryDate": "2026-06-25",
            },
        },
    }


@pytest.mark.anyio
async def test_supplier_acceptance_notifies_buyer_resident() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    assignment = _accepted_assignment(str(session_state.owner.id))

    await handle_supplier_reply_received(
        supplier_order_accepted_event(assignment),
        ProcurementEventContext(
            session_state=session_state,
            event_store=event_store,
        ),
    )

    notifications = session_state.snapshot.state["buyer_supplier_reply_notifications"]
    messages = session_state.snapshot.state["messages"]
    assert len(notifications) == 1
    assert notifications[0]["onTime"] is True
    assert len(messages) == 1
    assert messages[0]["buyerSupplierReplyNotificationId"] == notifications[0]["id"]
    assert "已回复跟单：PO-001" in messages[0]["content"]
    assert "可按期交付" in messages[0]["content"]
    assert session_state.order_snapshot is not None
    order_messages = session_state.order_snapshot.state["messages"]
    assert len(order_messages) == 1
    assert order_messages[0]["buyerSupplierOrderNotificationId"] == notifications[0]["id"]
    assert session_state.order_snapshot.state["unread"] is True
    assert [event.type for event in event_store.events] == [
        "message.assistant.created",
        "workflow.buyer.supplier_reply_received",
        "message.assistant.created",
        "workflow.buyer.supplier_order_session.updated",
    ]


def test_supplier_exception_message_includes_reason_and_requested_delivery() -> None:
    assignment = _accepted_assignment(str(uuid4()))
    assignment["status"] = "exception_reported"
    exception = {
        "id": str(uuid4()),
        "reason": "设备故障",
        "requestedDeliveryDate": "2026-06-28",
    }

    notification = buyer_supplier_reply_notification(assignment, exception=exception)

    assert notification is not None
    message = buyer_supplier_reply_message(notification)
    assert "已反馈交付异常：PO-001" in message
    assert "设备故障" in message
    assert "2026-06-28" in message


@pytest.mark.anyio
async def test_buyer_notification_target_users_deduplicate_and_fallback_to_role_owner() -> None:
    session_state = _FakeSessionState()

    assert await buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id=session_state.owner.id,
    ) == [session_state.owner.id]
    assert await buyer_notification_target_user_ids(
        session_state=session_state,
        buyer_user_id="not-a-uuid",
    ) == [session_state.owner.id]


@pytest.mark.anyio
async def test_buyer_supplier_order_session_notification_is_idempotent() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    assignment = _accepted_assignment(str(session_state.owner.id))
    notification = {
        "id": "notification-1",
        "eventAt": "2026-06-12T10:00:00+08:00",
        "orderSupplierId": assignment["id"],
        "purchaseOrderId": assignment["purchaseOrderId"],
        "orderNo": "PO-001",
        "supplierCode": "S-001",
        "supplierName": "测试供应商",
    }

    await notify_buyer_supplier_order_for_user(
        session_state=session_state,
        event_store=event_store,
        user_id=session_state.owner.id,
        assignment=assignment,
        notification=notification,
        message_content="供应商已更新订单。",
    )
    await notify_buyer_supplier_order_for_user(
        session_state=session_state,
        event_store=event_store,
        user_id=session_state.owner.id,
        assignment=assignment,
        notification=notification,
        message_content="供应商已更新订单。",
    )

    assert session_state.order_snapshot is not None
    assert len(session_state.order_snapshot.state["messages"]) == 1
    assert len(session_state.order_snapshot.state["buyer_supplier_order_notifications"]) == 1
    assert session_state.order_snapshot.state["unread"] is True
    assert [event.type for event in event_store.events] == [
        "message.assistant.created",
        "workflow.buyer.supplier_order_session.updated",
        "workflow.buyer.supplier_order_session.updated",
    ]
    updated_payload = event_store.events[-1].payload
    assert updated_payload["session"]["hasUnread"] is True
    assert updated_payload["session"]["conversationKind"] == "supplier_order"


@pytest.mark.anyio
async def test_buyer_followup_creates_supplier_order_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assignment = _accepted_assignment(str(uuid4()))
    assignment["supplierAuthUserId"] = str(uuid4())
    session_state = _FakeSupplierFollowupSessionState(assignment)
    event_bus = _FakeEventBus()

    class FakeSupplierOrderQuery:
        def __init__(self, _session_factory: Any) -> None:
            pass

        async def get_supplier_order_by_id(
            self,
            *,
            order_supplier_id: Any,
            active_only: bool = False,
        ) -> dict[str, Any] | None:
            assert str(order_supplier_id) == assignment["id"]
            assert active_only is True
            return assignment

    monkeypatch.setattr(
        agent_service_module.supplier_order_query,
        "SupplierOrderQuery",
        FakeSupplierOrderQuery,
    )
    service = AgentService(session_state=session_state, event_bus=event_bus)

    await service._notify_supplier_followup_request(
        action_payload={
            "orderSupplierId": assignment["id"],
            "orderNo": "PO-001",
            "message": "请反馈当前进度。",
        },
        result={"idempotencyKey": "followup:PO-001"},
        trace_id="trace-1",
    )

    order_messages = session_state.order_session.state["messages"]
    assert len(order_messages) == 1
    assert "采购员发起跟单" in order_messages[0]["content"]
    assert session_state.order_session.state["unread"] is True

    linked_sessions = session_state.resident.state["supplier_order_sessions"]
    assert len(linked_sessions) == 1
    assert linked_sessions[0]["sessionId"] == str(session_state.order_session.id)
    assert linked_sessions[0]["roleResidentKey"] == "supplier"
    assert linked_sessions[0]["conversationKind"] == "supplier_order"
    assert session_state.resident.state["unread"] is True

    assert [event.type for event in event_bus.events] == [
        "message.assistant.created",
        "message.assistant.created",
        "workflow.supplier.order_followup_session.updated",
        "workflow.supplier.followup_requested",
    ]


@pytest.mark.anyio
async def test_supplier_followup_handler_is_idempotent() -> None:
    assignment = _accepted_assignment(str(uuid4()))
    assignment["supplierAuthUserId"] = str(uuid4())
    session_state = _FakeSupplierFollowupSessionState(assignment)
    published: list[Any] = []

    async def get_supplier_order_by_id(
        *,
        order_supplier_id: Any,
        active_only: bool = False,
    ) -> dict[str, Any] | None:
        assert str(order_supplier_id) == assignment["id"]
        assert active_only is True
        return assignment

    async def publish(event_type: str, **kwargs: Any) -> None:
        published.append(SimpleNamespace(type=event_type, **kwargs))

    payload = {
        "orderSupplierId": assignment["id"],
        "orderNo": "PO-001",
        "message": "请反馈当前进度。",
    }
    result = {"idempotencyKey": "followup:PO-001"}

    await notify_supplier_followup_request(
        action_payload=payload,
        result=result,
        trace_id="trace-1",
        session_state=session_state,
        get_supplier_order_by_id=get_supplier_order_by_id,
        publish=publish,
    )
    await notify_supplier_followup_request(
        action_payload=payload,
        result=result,
        trace_id="trace-1",
        session_state=session_state,
        get_supplier_order_by_id=get_supplier_order_by_id,
        publish=publish,
    )

    assert len(session_state.order_session.state["messages"]) == 1
    assert len(session_state.resident.state["messages"]) == 1
    assert [event.type for event in published] == [
        "message.assistant.created",
        "message.assistant.created",
        "workflow.supplier.order_followup_session.updated",
        "workflow.supplier.followup_requested",
    ]


@pytest.mark.anyio
async def test_supplier_followup_handler_falls_back_to_partner_resident() -> None:
    assignment = _accepted_assignment(str(uuid4()))
    assignment.pop("supplierAuthUserId", None)
    assignment["payload"] = {
        "orderNo": "PO-001",
        "supplier": {"partnerId": "920208"},
    }
    session_state = _FakeSupplierFollowupSessionState(assignment)
    published: list[Any] = []

    async def get_supplier_order_by_id(
        *,
        order_supplier_id: Any,
        active_only: bool = False,
    ) -> dict[str, Any] | None:
        assert str(order_supplier_id) == assignment["id"]
        assert active_only is True
        return assignment

    async def publish(event_type: str, **kwargs: Any) -> None:
        published.append(SimpleNamespace(type=event_type, **kwargs))

    await notify_supplier_followup_request(
        action_payload={
            "orderSupplierId": assignment["id"],
            "orderNo": "PO-001",
            "message": "请反馈当前进度。",
        },
        result={"idempotencyKey": "followup:PO-001"},
        trace_id="trace-1",
        session_state=session_state,
        get_supplier_order_by_id=get_supplier_order_by_id,
        publish=publish,
    )

    assert session_state.partner_lookup_ids == [920208]
    assert len(session_state.resident.state["messages"]) == 1
    assert len(session_state.order_session.state["messages"]) == 1
    assert published[-1].type == "workflow.supplier.followup_requested"
