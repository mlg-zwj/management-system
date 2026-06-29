from datetime import datetime
from typing import Annotated

from fastapi import HTTPException, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.service.procurement_execution_service import ProcurementExecutionService
from utils.response_util import ResponseUtil

procurement_execution_controller = APIRouterPro(
    prefix='/api/ai/procurement',
    order_num=25,
    tags=['AI Management - Procurement Execution'],
    dependencies=[PreAuthDependency()],
)


@procurement_execution_controller.get(
    '/execution/summary',
    summary='ERP-authoritative procurement execution summary',
    description='Read ERP procurement execution summary for Agent workbench queues.',
    response_model=DataResponseModel[dict],
)
async def get_procurement_execution_summary(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurementExecutionService.summary_services(query_db, current_user)
    return ResponseUtil.success(data=result)


@procurement_execution_controller.get(
    '/execution/items',
    summary='ERP-authoritative procurement execution list',
    description='Paged real-time ERP procurement list for split, inquiry, award, order and followup.',
    response_model=DataResponseModel[dict],
)
async def list_procurement_execution_items(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    stage: Annotated[str, Query()] = 'all',
    keyword: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=100)] = 20,
    updated_after: Annotated[datetime | None, Query(alias='updatedAfter')] = None,
) -> Response:
    result = await ProcurementExecutionService.list_items_services(
        query_db,
        current_user,
        stage=stage,
        keyword=keyword,
        page_num=page_num,
        page_size=page_size,
        updated_after=updated_after,
    )
    return ResponseUtil.success(data=result)


@procurement_execution_controller.get(
    '/execution/items/{item_key}',
    summary='ERP-authoritative procurement execution detail',
    description='Read full real-time ERP procurement detail by itemKey.',
    response_model=DataResponseModel[dict],
)
async def get_procurement_execution_item_detail(
    item_key: str,
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await ProcurementExecutionService.get_item_detail_services(
            query_db,
            current_user,
            item_key=item_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ResponseUtil.success(data=result)


@procurement_execution_controller.get(
    '/supplier/orders',
    summary='ERP-authoritative supplier procurement orders',
    description='Paged real-time ERP supplier order list for current supplier account.',
    response_model=DataResponseModel[dict],
)
async def list_procurement_supplier_execution_orders(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    stage: Annotated[str, Query()] = 'all',
    keyword: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=100)] = 20,
    updated_after: Annotated[datetime | None, Query(alias='updatedAfter')] = None,
) -> Response:
    result = await ProcurementExecutionService.list_supplier_orders_services(
        query_db,
        current_user,
        stage=stage,
        keyword=keyword,
        page_num=page_num,
        page_size=page_size,
        updated_after=updated_after,
    )
    return ResponseUtil.success(data=result)


@procurement_execution_controller.get(
    '/supplier/orders/{item_key}',
    summary='ERP-authoritative supplier procurement order detail',
    description='Read full real-time ERP supplier order detail by itemKey.',
    response_model=DataResponseModel[dict],
)
async def get_procurement_supplier_execution_order_detail(
    item_key: str,
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await ProcurementExecutionService.get_supplier_order_detail_services(
            query_db,
            current_user,
            item_key=item_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ResponseUtil.success(data=result)
