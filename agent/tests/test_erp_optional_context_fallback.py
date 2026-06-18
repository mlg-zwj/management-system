from __future__ import annotations

import json
import asyncio
from types import SimpleNamespace
from uuid import uuid4

from starlette.requests import Request

from backend.app import dependencies
from backend.app.services import SessionSnapshot


def _json_request(payload: dict[str, object]) -> Request:
    body = json.dumps(payload).encode("utf-8")
    sent = False

    async def receive() -> dict[str, object]:
        nonlocal sent
        if sent:
            return {"type": "http.request", "body": b"", "more_body": False}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/sessions/session-id/messages",
            "headers": [(b"content-type", b"application/json")],
        },
        receive,
    )


def test_optional_erp_context_downgrades_connection_error(monkeypatch) -> None:
    request = _json_request({})

    def fake_context_skill(**_: object) -> dict[str, object]:
        return {
            "status": "connection_error",
            "message": "ERP current-user context timed out",
        }

    monkeypatch.setattr(dependencies, "run_erp_context_skill", fake_context_skill)

    erp_user = asyncio.run(
        dependencies.get_current_erp_user_optional(
            request,
            x_procurement_token="Bearer erp-token",
        )
    )

    assert erp_user is None
    assert request.state.erp_user_context_status == "connection_error"


def test_role_resident_message_owner_allows_matching_active_role_after_erp_timeout() -> None:
    session_id = uuid4()
    snapshot = SessionSnapshot(
        id=session_id,
        user_id=uuid4(),
        title="warehouse resident session",
        state={"roleResidentKey": "warehouse_user"},
    )
    request = _json_request({"content": "list warehouses", "activeRoleKey": "warehouse_user"})
    request.state.erp_user_context_status = "connection_error"

    class FakeSessionState:
        async def get_session(self, requested_session_id: str) -> SessionSnapshot | None:
            assert requested_session_id == str(session_id)
            return snapshot

        async def ensure_dev_user(self) -> SimpleNamespace:
            return SimpleNamespace(id=uuid4())

    result = asyncio.run(
        dependencies.require_session_owner(
            str(session_id),
            request,
            FakeSessionState(),
            None,
            None,
        )
    )

    assert result is snapshot
