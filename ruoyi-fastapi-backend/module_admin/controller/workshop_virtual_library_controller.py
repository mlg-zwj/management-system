from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.collaboration_auth import CollaborationAuthDependency, CollaborationCurrentUserDependency
from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.entity.vo.workshop_virtual_library_vo import (
    WorkshopVirtualFlowModel,
    WorkshopVirtualFlowQueryModel,
    WorkshopVirtualInboundModel,
    WorkshopVirtualInventoryModel,
    WorkshopVirtualInventoryQueryModel,
    WorkshopVirtualOutboundModel,
)
from module_admin.service.workshop_virtual_library_service import WorkshopVirtualLibraryService
from utils.response_util import ResponseUtil

workshop_virtual_library_controller = APIRouterPro(
    prefix='/api/workshop/virtual-library',
    order_num=24,
    tags=['Workshop Virtual Library'],
    dependencies=[CollaborationAuthDependency()],
)


@workshop_virtual_library_controller.post(
    '/inbound',
    summary='Create workshop virtual inventory inbound',
    response_model=DataResponseModel[dict],
)
async def inbound_virtual_library(
    request: Request,
    data: WorkshopVirtualInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await WorkshopVirtualLibraryService.inbound_services(query_db, data, current_user.user.user_id)
    return ResponseUtil.success(data=result)


@workshop_virtual_library_controller.post(
    '/outbound',
    summary='Deduct workshop virtual inventory outbound',
    response_model=DataResponseModel[dict],
)
async def outbound_virtual_library(
    request: Request,
    data: WorkshopVirtualOutboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await WorkshopVirtualLibraryService.outbound_services(query_db, data, current_user.user.user_id)
    return ResponseUtil.success(data=result)


@workshop_virtual_library_controller.get(
    '/list',
    summary='Get workshop virtual inventory list',
    response_model=PageResponseModel[WorkshopVirtualInventoryModel],
)
async def list_virtual_inventory(
    request: Request,
    query: Annotated[WorkshopVirtualInventoryQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await WorkshopVirtualLibraryService.list_inventory_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@workshop_virtual_library_controller.get(
    '/flow/list',
    summary='Get workshop virtual inventory flow list',
    response_model=PageResponseModel[WorkshopVirtualFlowModel],
)
async def list_virtual_flow(
    request: Request,
    query: Annotated[WorkshopVirtualFlowQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await WorkshopVirtualLibraryService.list_flow_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@workshop_virtual_library_controller.delete(
    '/{inventory_ids}',
    summary='Delete workshop virtual inventory traces',
    response_model=ResponseBaseModel,
)
async def delete_virtual_inventory(
    request: Request,
    inventory_ids: str,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    deleted_count = await WorkshopVirtualLibraryService.delete_inventory_services(query_db, inventory_ids)
    return ResponseUtil.success(msg=f'删除成功，共删除{deleted_count}条临时库记录')
