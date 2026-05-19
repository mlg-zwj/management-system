from typing import Annotated

from datetime import datetime

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.receive_site_vo import (
    SupplierReceiveSitePriorityModel,
    SupplierReceiveSitePriorityPageQueryModel,
)
from module_admin.service.supplier_receive_site_priority_service import SupplierReceiveSitePriorityService
from utils.response_util import ResponseUtil

supplier_receive_site_priority_controller = APIRouterPro(
    prefix='/purchase/receiveSitePriority',
    order_num=23,
    tags=['Purchase Management - Supplier Receive Site Priority'],
    dependencies=[PreAuthDependency()],
)


@supplier_receive_site_priority_controller.get(
    '/list',
    summary='Get supplier receive site priority list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSitePriority:list')],
)
async def get_supplier_receive_site_priority_list(
    request: Request,
    query: Annotated[SupplierReceiveSitePriorityPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await SupplierReceiveSitePriorityService.get_priority_list_services(query_db, query, True)
    return ResponseUtil.success(model_content=result)


@supplier_receive_site_priority_controller.post(
    '',
    summary='Add supplier receive site priority',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSitePriority:add')],
)
async def add_supplier_receive_site_priority(
    request: Request,
    priority_model: SupplierReceiveSitePriorityModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    priority_model.created_at = datetime.now()
    await SupplierReceiveSitePriorityService.add_priority_services(query_db, priority_model)
    return ResponseUtil.success(msg='新增成功')


@supplier_receive_site_priority_controller.put(
    '',
    summary='Edit supplier receive site priority',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:receiveSitePriority:edit')],
)
async def edit_supplier_receive_site_priority(
    request: Request,
    priority_model: SupplierReceiveSitePriorityModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    priority_model.updated_at = datetime.now()
    await SupplierReceiveSitePriorityService.edit_priority_services(query_db, priority_model)
    return ResponseUtil.success(msg='修改成功')
