from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.db.models import AgentSession
from backend.app.modules.approval.adapters.role_queue import resident_state_queue_items
from backend.app.modules.procurement.adapters.role_queue import (
    is_actionable_buyer_quote_notification,
    is_actionable_supplier_order,
)
from backend.app.modules.procurement.adapters import buyer_execution_visibility
from backend.app.modules.procurement.handlers.role_resident_sync import (
    sync_buyer_resident_quotes as _sync_buyer_resident_quotes,
    sync_purchase_manager_execution_state as _sync_purchase_manager_execution_state,
    sync_supplier_resident_orders as _sync_supplier_resident_orders,
)
from backend.app.services.session_state import SessionStateService
from backend.app.services.session_state import SessionSnapshot


class _ScalarRows:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return list(self._rows)


class _ExecuteResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def scalars(self) -> _ScalarRows:
        return _ScalarRows(self._rows)


class _FakeSession:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.commits = 0

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, _stmt: object) -> _ExecuteResult:
        return _ExecuteResult(self.rows)

    def add(self, row: Any) -> None:
        self.rows.append(row)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, _row: Any) -> None:
        return None


class _FakeSessionStatePatch:
    def __init__(self) -> None:
        self.patch: dict[str, Any] | None = None

    async def patch_state(self, session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        self.patch = patch
        return SessionSnapshot(
            id=session_id,
            user_id=uuid4(),
            title="供应商常驻会话",
            state=patch,
        )


class _FakePurchaseExecutionSessionState:
    def __init__(
        self,
        *,
        buyer_snapshot: SessionSnapshot | None,
        manager_snapshot: SessionSnapshot,
    ) -> None:
        self.buyer_snapshot = buyer_snapshot
        self.manager_snapshot = manager_snapshot
        self.patch: dict[str, Any] | None = None

    async def find_role_resident_session(self, role_key: str) -> SessionSnapshot | None:
        assert role_key == "purchase_user"
        return self.buyer_snapshot

    async def patch_state(self, session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        assert str(session_id) == str(self.manager_snapshot.id)
        self.patch = patch
        self.manager_snapshot = SessionSnapshot(
            id=self.manager_snapshot.id,
            user_id=self.manager_snapshot.user_id,
            title=self.manager_snapshot.title,
            state={**self.manager_snapshot.state, **patch},
        )
        return self.manager_snapshot


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def test_role_resident_session_normalizes_existing_title_and_role_metadata() -> None:
    now = datetime.now(timezone.utc)
    row = AgentSession(
        id=uuid4(),
        user_id=uuid4(),
        title="设计员常驻对话",
        state={
            "status": "warehouse_user_resident_idle",
            "sessionKind": "warehouse_user_resident",
            "roleResidentKey": "warehouse_user",
            "roleResidentLabel": "设计人员",
            "roleResidentTitle": "设计人员常驻会话",
            "messages": [],
        },
        created_at=now,
        updated_at=now,
    )
    fake_session = _FakeSession([row])
    service = SessionStateService(lambda: fake_session, redis_client=None)

    snapshot = _run(
        service.ensure_role_resident_session(
            role_key="warehouse_user",
            user_id=row.user_id,
            title="仓库人员常驻会话",
            welcome="这里是仓库人员常驻会话。",
            extra_state={
                "roleResidentLabel": "仓库人员",
                "roleResidentTitle": "仓库人员常驻会话",
            },
        )
    )

    assert fake_session.commits == 1
    assert snapshot.title == "仓库人员常驻会话"
    assert snapshot.state["status"] == "warehouse_user_resident_idle"
    assert snapshot.state["sessionKind"] == "warehouse_user_resident"
    assert snapshot.state["roleResidentKey"] == "warehouse_user"
    assert snapshot.state["roleResidentLabel"] == "仓库人员"
    assert snapshot.state["roleResidentTitle"] == "仓库人员常驻会话"


def test_role_resident_session_uses_canonical_purchase_user_key() -> None:
    now = datetime.now(timezone.utc)
    row = AgentSession(
        id=uuid4(),
        user_id=uuid4(),
        title="采购员常驻会话",
        state={
            "status": "purchase_user_resident_active",
            "sessionKind": "purchase_user_resident",
            "roleResidentKey": "purchase_user",
            "roleResidentLabel": "采购人员",
            "roleResidentTitle": "采购人员常驻会话",
            "buyer_procurement_tasks": [],
            "messages": [],
        },
        created_at=now,
        updated_at=now,
    )
    fake_session = _FakeSession([row])
    service = SessionStateService(lambda: fake_session, redis_client=None)

    snapshot = _run(
        service.ensure_role_resident_session(
            role_key="purchase_user",
            user_id=row.user_id,
            title="采购人员常驻会话",
            welcome="这里是采购人员常驻会话。",
            extra_state={
                "roleResidentLabel": "采购人员",
                "roleResidentTitle": "采购人员常驻会话",
            },
        )
    )

    assert fake_session.commits == 1
    assert snapshot.title == "采购人员常驻会话"
    assert snapshot.state["status"] == "purchase_user_resident_active"
    assert snapshot.state["sessionKind"] == "purchase_user_resident"
    assert snapshot.state["roleResidentKey"] == "purchase_user"
    assert snapshot.state["roleResidentLabel"] == "采购人员"
    assert snapshot.state["roleResidentTitle"] == "采购人员常驻会话"


def test_find_role_resident_session_reads_without_creating_missing_session() -> None:
    fake_session = _FakeSession([])
    service = SessionStateService(lambda: fake_session, redis_client=None)

    snapshot = _run(service.find_role_resident_session("purchase_user"))

    assert snapshot is None
    assert fake_session.rows == []
    assert fake_session.commits == 0


def test_find_role_resident_session_returns_existing_shared_session() -> None:
    now = datetime.now(timezone.utc)
    row = AgentSession(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "status": "purchase_user_resident_active",
            "sessionKind": "purchase_user_resident",
            "roleResidentKey": "purchase_user",
            "messages": [],
        },
        created_at=now,
        updated_at=now,
    )
    fake_session = _FakeSession([row])
    service = SessionStateService(lambda: fake_session, redis_client=None)

    snapshot = _run(service.find_role_resident_session("purchase_user"))

    assert snapshot is not None
    assert snapshot.id == row.id
    assert fake_session.commits == 0


def test_role_queue_helpers_only_mark_actionable_items() -> None:
    assert is_actionable_buyer_quote_notification({"status": "quote_collecting"})
    assert not is_actionable_buyer_quote_notification({"status": "quote_submitted_to_erp"})
    assert is_actionable_supplier_order({"status": "published"})
    assert not is_actionable_supplier_order({"status": "accepted"})
    assert is_actionable_supplier_order({"status": "exception_reported"})
    assert not is_actionable_supplier_order({"status": "expired"})


def test_role_queue_reads_existing_approval_inbox_by_role() -> None:
    items = resident_state_queue_items(
        "purchase_manager",
        {
            "purchase_manager_approval": {
                "rows": [
                    {
                        "requestId": 1,
                        "requestNo": "PR20260611001",
                        "title": "采购申请",
                    }
                ]
            }
        },
    )

    assert len(items) == 1
    assert items[0].title == "采购审批：PR20260611001"


def test_purchase_manager_execution_state_syncs_buyer_projection() -> None:
    task = {
        "id": "buyer-task-1",
        "status": "pending_split",
        "requestNo": "PR20260613100759",
        "details": [{"requestDetailId": 1}],
    }
    quote = {"id": "quote-1", "status": "quote_collecting", "orderNo": "PO-1"}
    buyer_snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "roleResidentKey": "purchase_user",
            "buyer_procurement_tasks": [task],
            "buyer_quote_notifications": [quote],
            "buyer_supplier_reply_notifications": [],
        },
    )
    manager_snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购主管常驻会话",
        state={
            "roleResidentKey": "purchase_manager",
            "buyer_procurement_tasks": [],
        },
    )
    session_state = _FakePurchaseExecutionSessionState(
        buyer_snapshot=buyer_snapshot,
        manager_snapshot=manager_snapshot,
    )

    updated = _run(
        _sync_purchase_manager_execution_state(
            session_state=session_state,  # type: ignore[arg-type]
            snapshot=manager_snapshot,
        )
    )

    assert session_state.patch == {
        "buyer_procurement_tasks": [task],
        "buyer_quote_notifications": [quote],
        "buyer_supplier_reply_notifications": [],
    }
    assert updated.state["buyer_procurement_tasks"] == [task]


def test_buyer_quote_sync_removes_stale_submitted_quote_notification() -> None:
    quote = {
        "id": "order-1:supplier-1",
        "purchaseOrderId": "order-1",
        "orderSupplierId": "supplier-1",
        "status": "quote_collecting",
        "orderNo": "PG20260614007",
    }
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "roleResidentKey": "purchase_user",
            "buyer_quote_notifications": [quote],
            "messages": [
                {
                    "role": "assistant",
                    "content": "供应商已提交报价。",
                    "buyerQuoteNotificationId": quote["id"],
                }
            ],
        },
    )
    session_state = _FakeSessionStatePatch()

    updated = _run(
        _sync_buyer_resident_quotes(
            session_state=session_state,  # type: ignore[arg-type]
            snapshot=snapshot,
            purchase_orders=[
                {
                    "id": "order-1",
                    "buyerUserId": str(snapshot.user_id),
                    "businessStage": "purchase",
                    "status": "accepted",
                    "orderNo": "PO202606140005",
                    "payload": {"businessStage": "purchase", "orderNo": "PO202606140005"},
                    "assignments": [{"id": "supplier-1", "status": "accepted"}],
                }
            ],
            buyer_user_id=str(snapshot.user_id),
            include_all=False,
        )
    )

    assert session_state.patch is not None
    assert session_state.patch["buyer_quote_notifications"] == []
    assert updated.state["buyer_quote_notifications"] == []


def test_buyer_resident_sync_removes_erp_terminal_procurement_items(monkeypatch) -> None:
    cancelled_task = {
        "id": "task-cancelled",
        "status": "pending_order",
        "requestNo": "PR-CANCELLED",
        "externalRequestId": "525",
    }
    active_task = {
        "id": "task-active",
        "status": "pending_split",
        "requestNo": "PR-ACTIVE",
        "externalRequestId": "526",
    }
    cancelled_quote = {
        "id": "quote-cancelled",
        "status": "quote_collecting",
        "requestNo": "PR-CANCELLED",
        "orderNo": "PG-CANCELLED",
    }
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "roleResidentKey": "purchase_user",
            "buyer_procurement_tasks": [cancelled_task, active_task],
            "buyer_procurement_task_history": [cancelled_task],
            "buyer_quote_notifications": [cancelled_quote],
            "messages": [],
        },
    )
    session_state = _FakeSessionStatePatch()

    async def fake_terminal_request_identities(_records, _settings):
        return {"PR-CANCELLED"}, {"525"}

    monkeypatch.setattr(
        buyer_execution_visibility.order_visibility_db,
        "terminal_purchase_request_identities_from_database",
        fake_terminal_request_identities,
    )

    updated = _run(
        _sync_buyer_resident_quotes(
            session_state=session_state,  # type: ignore[arg-type]
            snapshot=snapshot,
            purchase_orders=[],
            buyer_user_id=str(snapshot.user_id),
            include_all=True,
        )
    )

    assert session_state.patch is not None
    assert session_state.patch["buyer_procurement_tasks"] == [active_task]
    assert session_state.patch["buyer_procurement_task_history"] == []
    assert session_state.patch["buyer_quote_notifications"] == []
    assert updated.state["buyer_procurement_tasks"] == [active_task]


def test_role_queue_filters_design_approval_rows_by_actionable_flag() -> None:
    items = resident_state_queue_items(
        "design_manager",
        {
            "design_order_transfer": {
                "rows": [
                    {
                        "requestId": 1,
                        "requestNo": "PR-DESIGN-PENDING",
                        "approvalStatus": "design_pending",
                    },
                    {
                        "requestId": 2,
                        "requestNo": "PR-TRANSFERRED",
                        "approvalStatus": "pending",
                        "canDesignApprove": False,
                    },
                    {
                        "requestId": 3,
                        "requestNo": "PR-STALE-UNKNOWN",
                    },
                ]
            }
        },
    )

    assert len(items) == 1
    assert items[0].title == "设计审批：PR-DESIGN-PENDING"


def test_supplier_resident_sync_drops_orders_missing_from_active_list() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="供应商常驻会话",
        state={
            "status": "supplier_resident_active",
            "supplier_orders": [{"id": "old-order", "status": "published"}],
            "messages": [
                {"role": "assistant", "content": "历史说明"},
                {"role": "assistant", "supplierOrderId": "old-order", "content": "旧订单消息"},
            ],
        },
    )
    session_state = _FakeSessionStatePatch()

    updated = _run(
        _sync_supplier_resident_orders(
            session_state=session_state,  # type: ignore[arg-type]
            snapshot=snapshot,
            supplier_orders=[],
            erp_user=None,
        )
    )

    assert session_state.patch is not None
    assert updated.state["supplier_orders"] == []
    assert updated.state["messages"] == [{"role": "assistant", "content": "历史说明"}]
    assert updated.state["status"] == "supplier_resident_idle"


def test_supplier_resident_sync_persists_erp_partner_without_orders() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="供应商常驻会话",
        state={
            "status": "supplier_resident_idle",
            "supplier_orders": [],
            "messages": [],
        },
    )
    session_state = _FakeSessionStatePatch()

    updated = _run(
        _sync_supplier_resident_orders(
            session_state=session_state,  # type: ignore[arg-type]
            snapshot=snapshot,
            supplier_orders=[],
            erp_user=SimpleNamespace(
                partner_id_int=920207,
                partner_name="青岛韩跃金属制品有限公司",
            ),
        )
    )

    assert session_state.patch is not None
    assert updated.state["erpPartnerId"] == 920207
    assert updated.state["erpPartnerName"] == "青岛韩跃金属制品有限公司"
