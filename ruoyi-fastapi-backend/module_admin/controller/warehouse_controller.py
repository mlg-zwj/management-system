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
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.warehouse_vo import (
    WarehouseModel,
    WarehousePageQueryModel,
    DeleteWarehouseModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.warehouse_service import WarehouseService
from utils.log_util import logger
from utils.response_util import ResponseUtil

warehouse_controller = APIRouterPro(
    prefix='/system/warehouse', order_num=23, tags=['主数据-仓库管理'], dependencies=[PreAuthDependency()]
)

@warehouse_controller.get(
    '/list',
    summary='获取仓库分页列表接口',
    description='用于获取仓库分页列表',
    response_model=PageResponseModel[WarehouseModel],
    dependencies=[UserInterfaceAuthDependency('system:warehouse:list')],
)
async def get_system_warehouse_list(
    request: Request,
    warehouse_page_query: Annotated[WarehousePageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    warehouse_page_query_result = await WarehouseService.get_list_services(
        query_db, warehouse_page_query, is_page=True
    )
    logger.info('获取仓库列表成功')
    return ResponseUtil.success(model_content=warehouse_page_query_result)

@warehouse_controller.post(
    '',
    summary='新增仓库接口',
    description='用于新增仓库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:warehouse:add')],
)
@Log(title='仓库管理', business_type=BusinessType.INSERT)
async def add_system_warehouse(
    request: Request,
    add_warehouse: WarehouseModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_warehouse.created_by = current_user.user.user_id
    add_warehouse.created_at = datetime.now()
    await WarehouseService.add_services(query_db, add_warehouse)
    logger.info('新增仓库成功')
    return ResponseUtil.success(msg='新增成功')

@warehouse_controller.put(
    '',
    summary='编辑仓库接口',
    description='用于编辑仓库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:warehouse:edit')],
)
@Log(title='仓库管理', business_type=BusinessType.UPDATE)
async def edit_system_warehouse(
    request: Request,
    edit_warehouse: WarehouseModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_warehouse.updated_at = datetime.now()
    edit_warehouse.updated_by = current_user.user.user_id
    await WarehouseService.edit_services(query_db, edit_warehouse)
    logger.info('编辑仓库成功')
    return ResponseUtil.success(msg='修改成功')

@warehouse_controller.delete(
    '/{warehouse_ids}',
    summary='删除仓库接口',
    description='用于删除仓库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:warehouse:remove')],
)
@Log(title='仓库管理', business_type=BusinessType.DELETE)
async def delete_system_warehouse(
    request: Request,
    warehouse_ids: Annotated[str, Path(description='需要删除的仓库 ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_warehouse = DeleteWarehouseModel(ids=warehouse_ids)
    await WarehouseService.delete_services(query_db, delete_warehouse)
    logger.info('删除仓库成功')
    return ResponseUtil.success(msg='删除成功')

@warehouse_controller.get(
    '/{warehouse_id}',
    summary='获取仓库详情接口',
    description='用于获取指定仓库的详情信息',
    response_model=DynamicResponseModel[WarehouseModel],
    dependencies=[UserInterfaceAuthDependency('system:warehouse:query')],
)
async def query_detail_system_warehouse(
    request: Request,
    warehouse_id: Annotated[int, Path(description='仓库 ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    detail_warehouse_result = await WarehouseService.get_detail_services(query_db, warehouse_id)
    logger.info(f'获取warehouse_id为{warehouse_id}的信息成功')
    warehouse_model = WarehouseModel.model_validate(detail_warehouse_result) if detail_warehouse_result else None
    return ResponseUtil.success(model_content=warehouse_model)
