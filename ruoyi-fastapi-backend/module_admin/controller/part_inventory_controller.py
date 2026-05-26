from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.part_inventory_vo import (
    DeletePartInventoryModel,
    PartInventoryModel,
    PartInventoryPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.part_inventory_service import PartInventoryService
from utils.log_util import logger
from utils.response_util import ResponseUtil

part_inventory_controller = APIRouterPro(
    prefix='/system/partInventory',
    order_num=23,
    tags=['Warehouse Management - Part Inventory'],
    dependencies=[PreAuthDependency()],
)


@part_inventory_controller.get(
    '/list',
    summary='Get part inventory list',
    description='Get paginated part inventory list',
    response_model=PageResponseModel[PartInventoryModel],
    dependencies=[UserInterfaceAuthDependency('warehouse:partInventory:list')],
)
async def get_part_inventory_list(
    request: Request,
    part_inventory_page_query: Annotated[PartInventoryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartInventoryService.get_part_inventory_list_services(
        query_db, part_inventory_page_query, is_page=True
    )
    logger.info('Get part inventory list successfully')
    return ResponseUtil.success(model_content=result)


@part_inventory_controller.post(
    '',
    summary='Add part inventory',
    description='Add part inventory',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('warehouse:partInventory:add')],
)
@Log(title='Part Inventory', business_type=BusinessType.INSERT)
async def add_part_inventory(
    request: Request,
    add_part_inventory_data: PartInventoryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PartInventoryService.add_part_inventory_services(
        query_db,
        add_part_inventory_data,
        current_user.user.user_id,
    )
    logger.info('Add part inventory successfully')
    return ResponseUtil.success(msg='新增成功')


@part_inventory_controller.put(
    '',
    summary='Edit part inventory',
    description='Edit part inventory',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('warehouse:partInventory:edit')],
)
@Log(title='Part Inventory', business_type=BusinessType.UPDATE)
async def edit_part_inventory(
    request: Request,
    edit_part_inventory_data: PartInventoryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PartInventoryService.edit_part_inventory_services(
        query_db,
        edit_part_inventory_data,
        current_user.user.user_id,
    )
    logger.info('Edit part inventory successfully')
    return ResponseUtil.success(msg='修改成功')


@part_inventory_controller.get(
    '/{part_inventory_id}',
    summary='Get part inventory detail',
    description='Get part inventory detail by id',
    response_model=DynamicResponseModel[PartInventoryModel],
    dependencies=[UserInterfaceAuthDependency('warehouse:partInventory:query')],
)
async def query_detail_part_inventory(
    request: Request,
    part_inventory_id: Annotated[int, Path(description='Part inventory ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartInventoryService.get_part_inventory_detail_services(query_db, part_inventory_id)
    logger.info('Get part inventory detail successfully')
    return ResponseUtil.success(data=result)


@part_inventory_controller.delete(
    '/{part_inventory_ids}',
    summary='Delete part inventory',
    description='Hard delete part inventory by ids',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('warehouse:partInventory:remove')],
)
@Log(title='Part Inventory', business_type=BusinessType.DELETE)
async def delete_part_inventory(
    request: Request,
    part_inventory_ids: Annotated[str, Path(description='Part inventory IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_part_inventory_data = DeletePartInventoryModel(ids=part_inventory_ids)
    await PartInventoryService.delete_part_inventory_services(
        query_db,
        delete_part_inventory_data,
        current_user.user.user_id,
    )
    logger.info('Delete part inventory successfully')
    return ResponseUtil.success(msg='删除成功')
