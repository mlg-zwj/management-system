from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import NAMESPACE_URL, uuid4, uuid5

from backend.app.dependencies import ErpUserContext, get_effective_user, require_session_owner
from backend.app.services.session_state import SessionSnapshot


class FakeSessionState:
    def __init__(
        self,
        erp_user_id: str,
        *,
        session_user_id=None,
        session_state: dict | None = None,
    ) -> None:
        self.erp_identity = SimpleNamespace(
            id=uuid5(NAMESPACE_URL, f"agent:erp-user:{erp_user_id}")
        )
        self.auth_identity = SimpleNamespace(id=uuid4())
        self.session_user_id = session_user_id
        self.session_state = session_state or {"status": "created"}
        self.called: list[str] = []

    async def ensure_erp_user_identity(self, erp_user_id: str, *, user_name: str = ""):
        self.called.append(f"erp:{erp_user_id}:{user_name}")
        return self.erp_identity

    async def ensure_auth_user_identity(self, auth_user_id):
        self.called.append(f"auth:{auth_user_id}")
        return self.auth_identity

    async def ensure_dev_user(self):
        self.called.append("dev")
        return SimpleNamespace(id=uuid4())

    async def get_session(self, session_id: str):
        self.called.append(f"session:{session_id}")
        return SessionSnapshot(
            id=uuid4(),
            user_id=self.session_user_id or self.erp_identity.id,
            title="ERP 会话",
            state=self.session_state,
        )


def _erp_user() -> ErpUserContext:
    return ErpUserContext(
        token="erp-token",
        scope_type="supplier",
        user_id="920120",
        user_name="gys_qdkb",
        nick_name="青岛科宝",
        role_keys=(),
        permissions=(),
        partner_id="920208",
        partner_name="青岛科宝新材料科技有限公司",
        dept={},
        site={},
        raw={},
    )


def test_effective_user_prefers_erp_identity_when_both_tokens_exist() -> None:
    async def run() -> None:
        session_state = FakeSessionState("920120")
        current_user = SimpleNamespace(id=uuid4(), role="supplier")

        user = await get_effective_user(
            current_user=current_user,
            erp_user=_erp_user(),
            session_state=session_state,
        )

        assert user.id == session_state.erp_identity.id
        assert session_state.called == ["erp:920120:gys_qdkb"]

    asyncio.run(run())


def test_session_owner_check_prefers_erp_identity_when_both_tokens_exist() -> None:
    async def run() -> None:
        session_state = FakeSessionState("920120")
        current_user = SimpleNamespace(id=uuid4(), role="supplier")

        snapshot = await require_session_owner(
            session_id="session-1",
            session_state=session_state,
            current_user=current_user,
            erp_user=_erp_user(),
        )

        assert snapshot.user_id == session_state.erp_identity.id
        assert session_state.called == ["session:session-1", "erp:920120:gys_qdkb"]

    asyncio.run(run())


def test_erp_supplier_can_open_own_supplier_resident_session() -> None:
    async def run() -> None:
        session_state = FakeSessionState(
            "920120",
            session_state={
                "sessionKind": "supplier_resident",
                "roleResidentKey": "supplier",
                "erpPartnerId": 920208,
            },
        )

        snapshot = await require_session_owner(
            session_id="supplier-session",
            session_state=session_state,
            current_user=None,
            erp_user=_erp_user(),
        )

        assert snapshot.user_id == session_state.erp_identity.id
        assert session_state.called == ["session:supplier-session", "erp:920120:gys_qdkb"]

    asyncio.run(run())


def test_erp_supplier_can_open_partner_bound_supplier_resident_session() -> None:
    async def run() -> None:
        session_state = FakeSessionState(
            "920120",
            session_user_id=uuid4(),
            session_state={
                "sessionKind": "supplier_resident",
                "roleResidentKey": "supplier",
                "erpPartnerId": "920208",
            },
        )

        snapshot = await require_session_owner(
            session_id="supplier-session",
            session_state=session_state,
            current_user=None,
            erp_user=_erp_user(),
        )

        assert snapshot.state["erpPartnerId"] == "920208"

    asyncio.run(run())


def test_erp_supplier_can_open_partner_bound_supplier_followup_session() -> None:
    async def run() -> None:
        session_state = FakeSessionState(
            "920120",
            session_user_id=uuid4(),
            session_state={
                "sessionKind": "supplier_order_followup",
                "roleContextKey": "supplier",
                "erpPartnerId": "920208",
            },
        )

        snapshot = await require_session_owner(
            session_id="supplier-followup-session",
            session_state=session_state,
            current_user=None,
            erp_user=_erp_user(),
        )

        assert snapshot.state["sessionKind"] == "supplier_order_followup"

    asyncio.run(run())
