"""消息 API 路由，将会话处理委托给 AgentService。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.agent import AgentMessageResponse, AgentService
from backend.app.agent.service import AttachmentRef
from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_service,
    get_audit_log_writer,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_event_store,
    get_session_state_service,
    require_session_owner,
)
from backend.app.events.schemas import StandardEvent
from backend.app.services import AuditLogWriter, EventStore, SessionSnapshot, SessionStateService

router = APIRouter(prefix="/api/sessions", tags=["messages"])
UTC = timezone.utc


class SendMessageBody(BaseModel):
    """单条用户消息及可选上传附件的请求体。"""

    content: str = Field(min_length=1)
    display_content: str | None = Field(default=None, alias="displayContent")
    attachments: list[AttachmentRef] = Field(default_factory=list)
    activeRoleKey: str | None = None


class LocalMessageBody(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)
    meta: str | None = None
    id: str | None = None
    widgets: list[dict[str, Any]] = Field(default_factory=list)
    uiActions: list[dict[str, Any]] = Field(default_factory=list)
    interaction: dict[str, Any] | None = None


@router.post("/{session_id}/messages", response_model=AgentMessageResponse)
async def send_message(
    session_id: str,
    body: SendMessageBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> AgentMessageResponse:
    # 聊天消息主入口：前端只提交用户文本和附件引用；AgentService 只做普通对话编排。
    response = await agent_service.handle_message(
        session_id=session_id,
        content=body.content,
        display_content=body.display_content,
        trace_id=request.headers.get("x-trace-id"),
        attachments=body.attachments,
        bearer_token=_procurement_token(
            request.headers.get("x-procurement-token"),
            request.headers.get("x-erp-token"),
            request.headers.get("x-erp-authorization"),
        ),
        active_role_key=body.activeRoleKey,
        actor_role=(
            erp_user.display_role
            if erp_user
            else current_user.role if current_user else "dev"
        ),
    )
    await audit_log.write(
        action="agent.message",
        resource_type="agent_session",
        actor_user_id=snapshot.user_id,
        actor_ip=request.client.host if request.client else None,
        resource_id=session_id,
        metadata={
            "decision": response.decision,
        },
    )
    return response


@router.post("/{session_id}/messages/local", response_model=StandardEvent)
async def persist_local_message(
    session_id: str,
    body: LocalMessageBody,
    request: Request,
    event_store: Annotated[EventStore, Depends(get_event_store)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
) -> StandardEvent:
    """Persist UI-handled chat messages without invoking the agent."""

    clean_content = body.content.strip()
    if not clean_content:
        raise HTTPException(status_code=400, detail="message content cannot be empty")
    message = {
        "id": body.id or str(uuid4()),
        "role": body.role,
        "content": clean_content,
        "created_at": datetime.now(UTC).isoformat(),
    }
    if body.meta:
        message["meta"] = body.meta
    if body.widgets:
        message["widgets"] = body.widgets
    if body.uiActions:
        message["uiActions"] = body.uiActions
    if body.interaction:
        message["interaction"] = body.interaction

    current_messages = [
        item for item in snapshot.state.get("messages", []) if isinstance(item, dict)
    ]
    await session_state.patch_state(
        str(snapshot.id),
        {"messages": [*current_messages, message][-200:]},
    )
    return await event_store.publish(
        StandardEvent(
            type=f"message.{body.role}.created",
            layer="frontend",
            trace_id=request.headers.get("x-trace-id"),
            session_id=session_id,
            payload=message,
        )
    )


def _procurement_token(*headers: str | None) -> str | None:
    for header in headers:
        token = _token_value(header)
        if token:
            return token
    return None


def _token_value(header: str | None) -> str | None:
    value = (header or "").strip()
    if not value:
        return None
    scheme, _, token = value.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()
    return value
