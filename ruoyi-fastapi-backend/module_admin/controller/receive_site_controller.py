from typing import Annotated

from datetime import datetime

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.receive_site_vo import ReceiveSiteModel, ReceiveSitePageQueryModel
from module_admin.service.receive_site_service import ReceiveSiteService
from utils.response_util import ResponseUtil

receive_site_controller = APIRouterPro(
    prefix='/purchase/receiveSite',
    order_num=22,
    tags=['Purchase Management - Receive Site'],
    dependencies=[PreAuthDependency()],
)


@receive_site_controller.get(
    '/list',
    summary='Get receive site list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSite:list')],
)
async def get_receive_site_list(
    request: Request,
    query: Annotated[ReceiveSitePageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ReceiveSiteService.get_receive_site_list_services(query_db, query, True)
    return ResponseUtil.success(model_content=result)


@receive_site_controller.post(
    '',
    summary='Add receive site',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSite:add')],
)
async def add_receive_site(
    request: Request,
    site_model: ReceiveSiteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    site_model.created_at = datetime.now()
    await ReceiveSiteService.add_receive_site_services(query_db, site_model)
    return ResponseUtil.success(msg='新增成功')


@receive_site_controller.put(
    '',
    summary='Edit receive site',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSite:edit')],
)
async def edit_receive_site(
    request: Request,
    site_model: ReceiveSiteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    site_model.updated_at = datetime.now()
    await ReceiveSiteService.edit_receive_site_services(query_db, site_model)
    return ResponseUtil.success(msg='修改成功')
