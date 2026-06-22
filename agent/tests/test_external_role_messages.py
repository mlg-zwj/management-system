from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from backend.app.events import StandardEvent
from backend.app.routers.external_procurement import _notify_supplier_resident_sessions
from backend.app.routers.external_role_messages import (
    ExternalRoleMessageBody,
    create_external_role_message,
)
from backend.app.routers.role_notifications import clear_role_notifications
from backend.app.services import SessionSnapshot


class _FakeSessionState:
    def __init__(self) -> None:
        self.snapshots: dict[UUID, SessionSnapshot] = {}
        self.role_identity_keys: list[str] = []
        self.supplier_user_ids: list[UUID] = []
        self.patches: list[dict[str, Any]] = []

    async def ensure_role_resident_identity(self, role_key: str) -> Any:
        self.role_identity_keys.append(role_key)
        return SimpleNamespace(id=uuid4())

    async def ensure_role_resident_session(
        self,
        *,
        role_key: str,
        user_id: UUID,
        title: str | None = None,
        welcome: str | None = None,
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        for snapshot in self.snapshots.values():
            if snapshot.state.get("roleResidentKey") == role_key:
                return snapshot
        snapshot = SessionSnapshot(
            id=uuid4(),
            user_id=user_id,
            title=title,
            state={
                "status": f"{role_key}_resident_idle",
                "sessionKind": f"{role_key}_resident",
                "roleResidentKey": role_key,
                "messages": [],
                **(extra_state or {}),
            },
        )
        self.snapshots[snapshot.id] = snapshot
        return snapshot

    async def ensure_auth_user_identity(self, auth_user_id: UUID) -> Any:
        return SimpleNamespace(id=auth_user_id)

    async def ensure_supplier_resident_session(self, *, user_id: UUID) -> SessionSnapshot:
        self.supplier_user_ids.append(user_id)
        snapshot = SessionSnapshot(
            id=uuid4(),
            user_id=user_id,
            title="供应商常驻会话",
            state={
                "status": "supplier_resident_idle",
                "sessionKind": "supplier_resident",
                "roleResidentKey": "supplier",
                "messages": [],
            },
        )
        self.snapshots[snapshot.id] = snapshot
        return snapshot

    async def find_supplier_resident_sessions_by_partner_id(self, partner_id: int) -> list[SessionSnapshot]:
        return [
            snapshot
            for snapshot in self.snapshots.values()
            if snapshot.state.get("sessionKind") == "supplier_resident"
            and snapshot.state.get("erpPartnerId") == partner_id
        ]

    async def patch_state(self, session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        snapshot = self.snapshots[UUID(str(session_id))]
        updated = SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, **patch},
        )
        self.snapshots[updated.id] = updated
        self.patches.append(patch)
        return updated


class _FakeEventStore:
    def __init__(self) -> None:
        self.events: list[StandardEvent] = []

    async def publish(self, event: StandardEvent) -> StandardEvent:
        persisted = event.model_copy(update={"seq": len(self.events) + 1})
        self.events.append(persisted)
        return persisted


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def test_external_role_message_uses_shared_role_resident_profile() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()

    result = _run(
        create_external_role_message(
            ExternalRoleMessageBody(
                roleKey="purchase_user",
                topic="supplier_quote_received",
                content="供应商已提交报价，请查看。",
                payload={"orderNo": "PO-1"},
            ),
            session_state,  # type: ignore[arg-type]
            event_store,  # type: ignore[arg-type]
        )
    )

    assert session_state.role_identity_keys == ["purchase_user"]
    assert result["roleKey"] == "purchase_user"
    assert result["activeRole"]["key"] == "purchase_user"
    assert result["activeRole"]["source"] == "system_proactive"
    assert session_state.patches[-1]["status"] == "purchase_user_resident_active"
    assert session_state.patches[-1]["messages"][-1]["content"] == "供应商已提交报价，请查看。"
    assert session_state.patches[-1]["role_notifications"][-1]["content"] == "供应商已提交报价，请查看。"
    assert session_state.patches[-1]["role_notifications"][-1]["topic"] == "supplier_quote_received"
    assert [event.type for event in event_store.events] == [
        "message.assistant.created",
        "workflow.role.proactive_message_created",
    ]
    assert event_store.events[-1].payload["roleProfile"]["key"] == "purchase_user"
    assert event_store.events[-1].payload["topic"] == "supplier_quote_received"
    assert event_store.events[-1].payload["notification"]["topic"] == "supplier_quote_received"


def test_external_role_message_rejects_topic_outside_role_profile() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()

    with pytest.raises(HTTPException) as exc_info:
        _run(
            create_external_role_message(
                ExternalRoleMessageBody(
                    roleKey="purchase_user",
                    topic="design_approval_todo",
                    content="设计审批待办不应投给采购人员。",
                ),
                session_state,  # type: ignore[arg-type]
                event_store,  # type: ignore[arg-type]
            )
        )

    assert exc_info.value.status_code == 400
    assert session_state.role_identity_keys == []
    assert session_state.patches == []
    assert event_store.events == []


def test_clear_role_notifications_only_clears_notification_state() -> None:
    session_state = _FakeSessionState()
    role_owner = uuid4()
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=role_owner,
        title="采购人员常驻会话",
        state={
            "status": "purchase_user_resident_active",
            "sessionKind": "purchase_user_resident",
            "roleResidentKey": "purchase_user",
            "messages": [{"id": "message-1", "content": "保留历史消息"}],
            "buyer_procurement_tasks": [{"id": "task-1", "status": "pending_split"}],
            "role_notifications": [
                {
                    "id": "notice-1",
                    "topic": "supplier_quote_received",
                    "content": "供应商已提交报价，请查看。",
                    "created_at": "2026-06-22T00:00:00+00:00",
                }
            ],
        },
    )
    session_state.snapshots[snapshot.id] = snapshot

    result = _run(
        clear_role_notifications(
            "purchase_user",
            session_state,  # type: ignore[arg-type]
            SimpleNamespace(id=uuid4()),
            SimpleNamespace(role="admin"),
            None,
        )
    )

    assert result["roleNotifications"] == []
    assert session_state.patches[-1]["role_notifications"] == []
    updated = session_state.snapshots[snapshot.id]
    assert updated.state["messages"] == [{"id": "message-1", "content": "保留历史消息"}]
    assert updated.state["buyer_procurement_tasks"] == [{"id": "task-1", "status": "pending_split"}]


def test_supplier_external_role_message_requires_target_auth_user() -> None:
    with pytest.raises(HTTPException) as exc_info:
        _run(
            create_external_role_message(
                ExternalRoleMessageBody(
                    roleKey="supplier",
                    topic="delivery_followup",
                    content="请更新交付进度。",
                ),
                _FakeSessionState(),  # type: ignore[arg-type]
                _FakeEventStore(),  # type: ignore[arg-type]
            )
        )

    assert exc_info.value.status_code == 400


def test_procurement_supplier_notify_publishes_role_proactive_event() -> None:
    supplier_auth_user_id = uuid4()
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()

    _run(
        _notify_supplier_resident_sessions(
            session_state=session_state,  # type: ignore[arg-type]
            event_store=event_store,  # type: ignore[arg-type]
            assignments=[
                {
                    "id": "assignment-1",
                    "status": "published",
                    "supplierAuthUserId": str(supplier_auth_user_id),
                    "payload": {
                        "requiresPrice": False,
                        "orderNo": "PO-1",
                        "details": [{"line": 1}],
                    },
                }
            ],
        )
    )

    assert session_state.supplier_user_ids == [supplier_auth_user_id]
    assert session_state.patches[-1]["activeRole"]["key"] == "supplier"
    assert session_state.patches[-1]["activeRole"]["source"] == "system_proactive"
    assert session_state.patches[-1]["supplier_orders"][0]["id"] == "assignment-1"
    assert [event.type for event in event_store.events] == [
        "message.assistant.created",
        "workflow.role.proactive_message_created",
        "workflow.supplier.order_received",
    ]
    assert event_store.events[1].payload["topic"] == "award_received"
    assert event_store.events[1].payload["roleProfile"]["key"] == "supplier"


def test_procurement_supplier_notify_falls_back_to_erp_partner_session() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    supplier_user_id = uuid4()
    resident = SessionSnapshot(
        id=uuid4(),
        user_id=supplier_user_id,
        title="供应商常驻会话",
        state={
            "status": "supplier_resident_idle",
            "sessionKind": "supplier_resident",
            "roleResidentKey": "supplier",
            "erpPartnerId": 9001,
            "messages": [],
        },
    )
    session_state.snapshots[resident.id] = resident

    _run(
        _notify_supplier_resident_sessions(
            session_state=session_state,  # type: ignore[arg-type]
            event_store=event_store,  # type: ignore[arg-type]
            assignments=[
                {
                    "id": "assignment-partner",
                    "status": "published",
                    "payload": {
                        "requiresPrice": False,
                        "orderNo": "PO-PARTNER",
                        "details": [{"line": 1}],
                        "supplier": {
                            "partnerId": 9001,
                            "supplierName": "青岛韩跃金属制品有限公司",
                        },
                    },
                }
            ],
        )
    )

    assert session_state.supplier_user_ids == []
    assert session_state.patches[-1]["supplier_orders"][0]["id"] == "assignment-partner"
    assert event_store.events[-1].type == "workflow.supplier.order_received"
