"""External entrypoint for system-initiated role conversations."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent.role_proactive_messages import (
    append_role_proactive_message,
    ensure_role_proactive_session,
)
from backend.app.agent.role_profiles import role_profile_for_key
from backend.app.dependencies import get_event_store, get_session_state_service
from backend.app.routers.external_procurement import require_external_procurement_token
from backend.app.services import EventStore, SessionStateService

router = APIRouter(prefix="/api/external/role-messages", tags=["external-role-messages"])


class ExternalRoleMessageBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    roleKey: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    content: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)
    targetAuthUserId: UUID | None = None
    authUserId: UUID | None = None
    title: str | None = None

    @property
    def resolved_target_auth_user_id(self) -> UUID | None:
        return self.targetAuthUserId or self.authUserId


@router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_role_message(
    body: ExternalRoleMessageBody,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
) -> dict[str, Any]:
    profile = role_profile_for_key(body.roleKey)
    if profile is None:
        raise HTTPException(status_code=400, detail="未知角色模板，无法投递主动消息。")
    if body.topic not in profile.proactive_topics:
        raise HTTPException(status_code=400, detail="该角色不支持此主动消息主题。")
    try:
        snapshot = await ensure_role_proactive_session(
            session_state=session_state,
            role_key=profile.key,
            target_auth_user_id=body.resolved_target_auth_user_id,
            title=body.title,
        )
        updated = await append_role_proactive_message(
            session_state=session_state,
            event_store=event_store,
            snapshot=snapshot,
            role_key=profile.key,
            topic=body.topic,
            content=body.content,
            payload=_model_payload(body),
            state_patch=_status_patch(profile.key),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "sessionId": str(updated.id),
        "roleKey": profile.key,
        "topic": body.topic,
        "activeRole": updated.state.get("activeRole"),
        "roleProfile": updated.state.get("roleProfile"),
    }


def _status_patch(role_key: str) -> dict[str, Any]:
    if role_key == "supplier":
        return {"status": "supplier_resident_active"}
    return {"status": f"{role_key}_resident_active"}


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}
