import os
import secrets
from typing import Annotated, Any

from fastapi import Body, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from exceptions.exception import AuthException
from module_admin.service.procurement_agent_callback_service import ProcurementAgentCallbackService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.response_util import ResponseUtil


procurement_agent_callback_controller = APIRouterPro(
    prefix='/api/agent/procurement',
    order_num=24,
    tags=['Procurement AI Agent Callback'],
)


def _callback_token() -> str:
    return (
        os.getenv('PROCUREMENT_AGENT_CALLBACK_TOKEN')
        or os.getenv('PROCUREMENT_AI_ADMIN_TOKEN')
        or 'change-me'
    ).strip()


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(' ', 1)
    if len(parts) == 2 and parts[0].lower() == 'bearer':
        return parts[1].strip()
    return authorization.strip()


def _verify_callback_token(authorization: str | None, x_admin_token: str | None) -> None:
    expected = _callback_token()
    provided = (x_admin_token or _extract_bearer_token(authorization) or '').strip()
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise AuthException(data='', message='采购 AI 回调令牌无效')


async def _handle_callback(
    request: Request,
    payload: dict[str, Any],
    query_db: AsyncSession,
    authorization: str | None,
    x_admin_token: str | None,
    *,
    default_event_type: str,
) -> Response:
    _verify_callback_token(authorization, x_admin_token)
    result = await ProcurementAgentCallbackService.handle_callback(
        query_db,
        payload=payload or {},
        default_event_type=default_event_type,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@procurement_agent_callback_controller.post('/quote-results', summary='Receive procurement AI quote result callback')
async def receive_quote_results(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    return await _handle_callback(
        request,
        payload,
        query_db,
        authorization,
        x_admin_token,
        default_event_type='quote_results_submitted',
    )


@procurement_agent_callback_controller.post('/events', summary='Receive generic procurement AI callback event')
async def receive_procurement_events(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    return await _handle_callback(
        request,
        payload,
        query_db,
        authorization,
        x_admin_token,
        default_event_type='procurement_ai_callback',
    )


@procurement_agent_callback_controller.post('/order-acceptance', summary='Receive procurement AI order acceptance callback')
async def receive_order_acceptance(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    return await _handle_callback(
        request,
        payload,
        query_db,
        authorization,
        x_admin_token,
        default_event_type='supplier_order_accepted',
    )


@procurement_agent_callback_controller.post('/exceptions', summary='Receive procurement AI exception callback')
async def receive_procurement_exceptions(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    return await _handle_callback(
        request,
        payload,
        query_db,
        authorization,
        x_admin_token,
        default_event_type='procurement_ai_exception',
    )


@procurement_agent_callback_controller.post('/followups', summary='Receive procurement AI follow-up callback')
async def receive_followups(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    return await _handle_callback(
        request,
        payload,
        query_db,
        authorization,
        x_admin_token,
        default_event_type='followup_event',
    )


@procurement_agent_callback_controller.get('/health', summary='Check procurement AI backend health through ERP')
async def check_procurement_ai_health(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    _verify_callback_token(authorization, x_admin_token)
    health = await ProcurementAiAdapter.health_check()
    return ResponseUtil.success(data={'provider': ProcurementAiAdapter.PROVIDER, 'health': health})
