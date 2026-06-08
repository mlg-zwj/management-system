from typing import Annotated, Any

from fastapi import Body, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_action_service import ProcurementAgentActionService
from utils.response_util import ResponseUtil


procurement_agent_action_controller = APIRouterPro(
    prefix='/api/agent/procurement/actions',
    order_num=24,
    tags=['Procurement AI Agent Actions'],
    dependencies=[PreAuthDependency()],
)


def _payload_with_idempotency(
    payload: dict[str, Any] | None,
    idempotency_key: str | None,
    x_idempotency_key: str | None,
) -> dict[str, Any]:
    action_payload = dict(payload or {})
    header_key = (idempotency_key or x_idempotency_key or '').strip()
    if header_key and not (action_payload.get('idempotencyKey') or action_payload.get('idempotency_key')):
        action_payload['idempotencyKey'] = header_key
    return action_payload


async def _handle_action(
    *,
    action_name: str,
    query_db: AsyncSession,
    current_user: CurrentUserModel,
    payload: dict[str, Any] | None,
    idempotency_key: str | None,
    x_idempotency_key: str | None,
) -> Response:
    result = await ProcurementAgentActionService.handle_action(
        query_db,
        action_name=action_name,
        payload=_payload_with_idempotency(payload, idempotency_key, x_idempotency_key),
        current_user=current_user,
    )
    return ResponseUtil.success(data=result)


@procurement_agent_action_controller.post(
    '/dispatch-quote',
    summary='Dispatch supplier quote tasks for procurement AI conversation',
    response_model=DataResponseModel[dict],
)
async def dispatch_quote(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='dispatch_quote',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )


@procurement_agent_action_controller.post(
    '/quote-results',
    summary='Submit collected supplier quote results with current ERP user token',
    response_model=DataResponseModel[dict],
)
async def submit_quote_results(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='submit_quote_results',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )


@procurement_agent_action_controller.post(
    '/award',
    summary='Award supplier acceptance stage for procurement AI conversation',
    response_model=DataResponseModel[dict],
)
async def award_supplier_acceptance(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='award_supplier_acceptance',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )


@procurement_agent_action_controller.post(
    '/supplier-reply',
    summary='Submit supplier quote, order acceptance, or rejection with current ERP user token',
    response_model=DataResponseModel[dict],
)
async def supplier_reply(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='supplier_reply',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )


@procurement_agent_action_controller.post(
    '/exceptions',
    summary='Submit supplier or follow-up exception with current ERP user token',
    response_model=DataResponseModel[dict],
)
async def supplier_exception(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='supplier_exception',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )


@procurement_agent_action_controller.post(
    '/followups',
    summary='Submit procurement follow-up event with current ERP user token',
    response_model=DataResponseModel[dict],
)
async def followup_status(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    payload: Annotated[dict[str, Any] | None, Body()] = None,
    idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key')] = None,
    x_idempotency_key: Annotated[str | None, Header(alias='x-idempotency-key')] = None,
) -> Response:
    return await _handle_action(
        action_name='followup_status',
        query_db=query_db,
        current_user=current_user,
        payload=payload,
        idempotency_key=idempotency_key,
        x_idempotency_key=x_idempotency_key,
    )
