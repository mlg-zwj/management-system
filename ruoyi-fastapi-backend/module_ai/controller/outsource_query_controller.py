from typing import Annotated

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_action_vo import OutsourceAiActionRequestModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_ai.service.outsource_action_service import OutsourceActionService
from module_ai.service.outsource_query_service import OutsourceQueryService
from utils.response_util import ResponseUtil

outsource_query_controller = APIRouterPro(
    prefix='/api/ai/outsource',
    order_num=25,
    tags=['AI Management - Outsource Query'],
    dependencies=[PreAuthDependency()],
)


@outsource_query_controller.post(
    '/query',
    summary='Query current-user outsource records for AI conversation',
    description='Read-only current-user outsource order/batch/project query endpoint for Agent.',
    response_model=DataResponseModel[dict],
)
async def query_outsource_for_ai(
    request: Request,
    payload: OutsourceAiQueryRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await OutsourceQueryService.query_services(
        query_db,
        payload,
        current_user,
    )
    return ResponseUtil.success(data=result)


@outsource_query_controller.post(
    '/action',
    summary='Run outsource project decision/inquiry actions for AI conversation',
    description='Write actions such as project decision and processor inquiry dispatch.',
    response_model=DataResponseModel[dict],
)
async def run_outsource_action_for_ai(
    request: Request,
    payload: OutsourceAiActionRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await OutsourceActionService.run_action(
        query_db,
        payload,
        current_user,
    )
    return ResponseUtil.success(data=result)
