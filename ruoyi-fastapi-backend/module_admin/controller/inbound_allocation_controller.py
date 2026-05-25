from datetime import datetime
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel
from module_admin.entity.vo.inbound_allocation_vo import (
    InboundAllocationModel,
    InboundAllocationPageQueryModel,
    DeleteInboundAllocationModel,
    AllocateToMoldModel,
    ReleaseInboundToFreeStockModel,

    
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.inbound_allocation_service import InboundAllocationService
from utils.log_util import logger
from utils.response_util import ResponseUtil

inbound_allocation_controller = APIRouterPro(
    prefix='/inbound/allocation', order_num=28, tags=['仓库管理-入库分配'], dependencies=[PreAuthDependency()]
)


@inbound_allocation_controller.get(
    '/list',
    summary='获取入库分配列表接口',
    description='用于获取入库分配列表',
    response_model=PageResponseModel[InboundAllocationModel],
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:list')],
)
async def get_allocation_list(
    request: Request,
    query_object: Annotated[InboundAllocationPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    result = await InboundAllocationService.get_allocation_list_services(query_db, query_object, is_page=True)
    logger.info('获取入库分配列表成功')
    return ResponseUtil.success(model_content=result)


@inbound_allocation_controller.get(
    '/{allocation_id}',
    summary='获取入库分配详情接口',
    description='用于获取指定入库分配的详情信息',
    response_model=DynamicResponseModel[InboundAllocationModel],
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:query')],
)
async def query_allocation_detail(
    request: Request,
    allocation_id: Annotated[int, Path(description='分配记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    allocation = await InboundAllocationService.get_allocation_detail_services(query_db, allocation_id)
    logger.info('获取入库分配详情成功')
    return ResponseUtil.success(data=allocation)


@inbound_allocation_controller.get(
    '/requirements/{material_id}',
    summary='获取物料需求模具列表接口',
    description='用于获取需要指定物料的模具列表',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:list')],
)
async def get_material_requirements(
    request: Request,
    material_id: Annotated[int, Path(description='物料ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    inbound_detail_id = request.query_params.get('inboundDetailId') or request.query_params.get('inbound_detail_id')
    inbound_detail_id = int(inbound_detail_id) if inbound_detail_id not in (None, '') else None
    requirements = await InboundAllocationService.get_mold_requirements_services(
        query_db,
        material_id,
        inbound_detail_id=inbound_detail_id,
    )
    logger.info('获取物料需求模具列表成功')
    return ResponseUtil.success(data=requirements)


@inbound_allocation_controller.post(
    '/allocate',
    summary='分配入库物料到模具接口',
    description='用于将入库物料分配到模具',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:add')],
)
@Log(title='入库分配', business_type=BusinessType.INSERT)
async def allocate_to_mold(
    request: Request,
    allocate_data: AllocateToMoldModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await InboundAllocationService.allocate_to_mold_services(query_db, allocate_data, current_user.user.user_id)
    logger.info('分配入库物料到模具成功')
    return ResponseUtil.success(msg='分配成功')


@inbound_allocation_controller.post(
    '/free-stock',
    summary='release inbound remainder to free stock',
    description='release unassigned inbound detail quantity to free stock',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:add')],
)
@Log(title='入库余量转空闲料', business_type=BusinessType.UPDATE)
async def release_to_free_stock(
    request: Request,
    release_data: ReleaseInboundToFreeStockModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await InboundAllocationService.release_to_free_stock_services(query_db, release_data, current_user.user.user_id)
    logger.info('入库余量转空闲料成功')
    return ResponseUtil.success(msg='转空闲料成功')


@inbound_allocation_controller.delete(
    '/{allocation_ids}',
    summary='删除入库分配接口',
    description='用于删除入库分配',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('inbound:allocation:remove')],
)
@Log(title='入库分配', business_type=BusinessType.DELETE)
async def delete_allocation(
    request: Request,
    allocation_ids: Annotated[str, Path(description='需要删除的分配ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_data = DeleteInboundAllocationModel(ids=allocation_ids)
    await InboundAllocationService.delete_allocation_services(query_db, delete_data)
    logger.info('删除入库分配成功')
    return ResponseUtil.success(msg='删除成功')
