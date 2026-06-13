from typing import Any
from uuid import uuid4

from starlette.requests import Request

from backend.app.agent.service import AgentMessageResponse
from backend.app.dependencies import ErpUserContext
from backend.app.routers.scheduling import submit_scheduling_action
from backend.app.services.session_state import SessionSnapshot


class _FakeAgentService:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def submit_scheduling_interaction(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None = None,
    ) -> AgentMessageResponse:
        self.calls.append({"snapshot": snapshot, "payload": payload, "trace_id": trace_id})
        return AgentMessageResponse(
            session_id=str(snapshot.id),
            decision="scheduling.action.formal_schedule_part",
            assistant_message="ok",
            status="created",
        )


class _FakeAuditLogWriter:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def write(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)


def _request() -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(b"x-trace-id", b"trace-1")],
            "client": ("127.0.0.1", 12345),
        }
    )


def _snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="排产人员常驻会话",
        state={"status": "created", "roleResidentKey": "production_planner"},
    )


def _erp_user() -> ErpUserContext:
    return ErpUserContext(
        token="erp-token",
        scope_type="buyer",
        user_id="1001",
        user_name="planner",
        nick_name="排产员",
        role_keys=("production_planner",),
        permissions=(),
        partner_id=None,
        partner_name=None,
        dept={},
        site={},
        raw={"permissions": []},
    )


def test_scheduling_action_route_writes_audit_log() -> None:
    import asyncio

    service = _FakeAgentService()
    audit_log = _FakeAuditLogWriter()
    snapshot = _snapshot()
    body = {
        "actionType": "scheduling.formal_schedule.confirm",
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "confirmed": True,
        "idempotencyKey": "scheduling:formal:1",
    }

    response = asyncio.run(
        submit_scheduling_action(
            session_id=str(snapshot.id),
            body=body,
            request=_request(),
            agent_service=service,  # type: ignore[arg-type]
            audit_log=audit_log,  # type: ignore[arg-type]
            snapshot=snapshot,
            erp_user=_erp_user(),
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_part"
    assert service.calls[0]["trace_id"] == "trace-1"
    assert audit_log.calls
    call = audit_log.calls[0]
    assert call["action"] == "scheduling.action"
    assert call["resource_type"] == "agent_session"
    assert call["actor_user_id"] == snapshot.user_id
    assert call["resource_id"] == str(snapshot.id)
    assert call["metadata"]["actionType"] == "scheduling.formal_schedule.confirm"
    assert call["metadata"]["decision"] == "scheduling.action.formal_schedule_part"
    assert call["metadata"]["idempotencyKey"] == "scheduling:formal:1"
