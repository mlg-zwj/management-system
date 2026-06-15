"""消息 API 路由，将会话处理委托给 AgentService。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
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
    require_session_owner,
)
from backend.app.services import AuditLogWriter, SessionSnapshot

router = APIRouter(prefix="/api/sessions", tags=["messages"])


class SendMessageBody(BaseModel):
    """单条用户消息及可选上传附件的请求体。"""

    content: str = Field(min_length=1)
    display_content: str | None = Field(default=None, alias="displayContent")
    attachments: list[AttachmentRef] = Field(default_factory=list)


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
        actor_role=erp_user.display_role if erp_user else current_user.role if current_user else "dev",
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
