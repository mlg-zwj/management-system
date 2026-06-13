from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.procurement_query_vo import ProcurementAiQueryRequestModel
from module_ai.service.procurement_query_service import ProcurementQueryService
from utils.response_util import ResponseUtil

procurement_query_controller = APIRouterPro(
    prefix='/api/ai/procurement',
    order_num=24,
    tags=['AI Management - Procurement Query'],
    dependencies=[PreAuthDependency()],
)


@procurement_query_controller.post(
    '/query',
    summary='Query current-user procurement records for AI conversation',
    description='Read-only current-user procurement order/detail/dispatch query endpoint for Agent.',
    response_model=DataResponseModel[dict],
)
async def query_procurement_for_ai(
    request: Request,
    payload: ProcurementAiQueryRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurementQueryService.query_services(
        query_db,
        payload,
        current_user,
    )
    return ResponseUtil.success(data=result)


@procurement_query_controller.get(
    '/suppliers',
    summary='List ERP suppliers for AI procurement workbench',
    description='Read-only supplier list from ERP partner table for Agent procurement interaction.',
    response_model=DataResponseModel[dict],
)
async def list_procurement_suppliers_for_ai(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    keyword: Annotated[str | None, Query()] = None,
    receive_site: Annotated[str | None, Query(alias='receiveSite')] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> Response:
    result = await ProcurementQueryService.list_suppliers(
        query_db,
        current_user,
        keyword=keyword,
        receive_site=receive_site,
        limit=limit,
    )
    return ResponseUtil.success(data=result)
