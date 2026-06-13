from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from backend.app.routers.procurement_orders import (
    _buyer_supplier_reply_message,
    _buyer_supplier_reply_notification,
    _notify_buyer_supplier_reply_received,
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

    await _notify_buyer_supplier_reply_received(
        session_state=session_state,
        event_store=event_store,
        assignment=assignment,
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

    notification = _buyer_supplier_reply_notification(assignment, exception=exception)

    assert notification is not None
    message = _buyer_supplier_reply_message(notification)
    assert "已反馈交付异常：PO-001" in message
    assert "设备故障" in message
    assert "2026-06-28" in message
