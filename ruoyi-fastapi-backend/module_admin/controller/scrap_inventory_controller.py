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
from module_admin.entity.vo.scrap_inventory_vo import (
    DeleteScrapInventoryModel,
    ScrapInventoryFlowModel,
    ScrapInventoryFlowQueryModel,
    ScrapInventoryModel,
    ScrapInventoryQueryModel,
    ScrapInventorySaveModel,
    ScrapInventoryTransferModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.scrap_inventory_service import ScrapInventoryService
from utils.log_util import logger
from utils.response_util import ResponseUtil

scrap_inventory_controller = APIRouterPro(
    prefix='/material/scrap',
    order_num=25,
    tags=['仓储管理-废料库存'],
    dependencies=[PreAuthDependency()],
)


@scrap_inventory_controller.get(
    '/list',
    summary='获取废料库存列表',
    response_model=PageResponseModel[ScrapInventoryModel],
    dependencies=[UserInterfaceAuthDependency('material:scrap:list')],
)
async def get_scrap_inventory_list(
    request: Request,
    query_object: Annotated[ScrapInventoryQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ScrapInventoryService.get_list_services(query_db, query_object, is_page=True)
    logger.info('获取废料库存列表成功')
    return ResponseUtil.success(model_content=result)


@scrap_inventory_controller.get(
    '/flow/list',
    summary='鑾峰彇搴熸枡搴撳瓨娴佹按',
    response_model=PageResponseModel[ScrapInventoryFlowModel],
    dependencies=[UserInterfaceAuthDependency('material:scrap:query')],
)
async def get_scrap_inventory_flow_list(
    request: Request,
    query_object: Annotated[ScrapInventoryFlowQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ScrapInventoryService.get_flow_list_services(query_db, query_object, is_page=True)
    logger.info('鑾峰彇搴熸枡搴撳瓨娴佹按鎴愬姛')
    return ResponseUtil.success(model_content=result)


@scrap_inventory_controller.get(
    '/{scrap_id}',
    summary='获取废料库存详情',
    response_model=DynamicResponseModel[ScrapInventoryModel],
    dependencies=[UserInterfaceAuthDependency('material:scrap:query')],
)
async def get_scrap_inventory_detail(
    request: Request,
    scrap_id: Annotated[int, Path(description='废料库存ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ScrapInventoryService.get_detail_services(query_db, scrap_id)
    logger.info('获取废料库存详情成功')
    return ResponseUtil.success(model_content=result)


@scrap_inventory_controller.post(
    '',
    summary='新增废料库存',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:scrap:add')],
)
@Log(title='废料库存', business_type=BusinessType.INSERT)
async def add_scrap_inventory(
    request: Request,
    model: ScrapInventorySaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    user_id = current_user.user.user_id if current_user and current_user.user else None
    await ScrapInventoryService.add_services(query_db, model, user_id)
    logger.info('新增废料库存成功')
    return ResponseUtil.success(msg='新增成功')


@scrap_inventory_controller.post(
    '/transfer',
    summary='浠庣墿鏂欐壒娆¤浆鍏ュ簾鏂欏簱瀛?',
    response_model=DynamicResponseModel[ScrapInventoryModel],
    dependencies=[UserInterfaceAuthDependency('material:scrap:transfer')],
)
@Log(title='搴熸枡搴撳瓨', business_type=BusinessType.INSERT)
async def transfer_scrap_inventory(
    request: Request,
    model: ScrapInventoryTransferModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    user_id = current_user.user.user_id if current_user and current_user.user else None
    result = await ScrapInventoryService.transfer_from_batch_services(query_db, model, user_id)
    logger.info('浠庣墿鏂欐壒娆¤浆鍏ュ簾鏂欏簱瀛樻垚鍔?')
    return ResponseUtil.success(data=result)


@scrap_inventory_controller.put(
    '/{scrap_id}',
    summary='修改废料库存',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:scrap:edit')],
)
@Log(title='废料库存', business_type=BusinessType.UPDATE)
async def update_scrap_inventory(
    request: Request,
    scrap_id: Annotated[int, Path(description='废料库存ID')],
    model: ScrapInventorySaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    user_id = current_user.user.user_id if current_user and current_user.user else None
    await ScrapInventoryService.edit_services(query_db, scrap_id, model, user_id)
    logger.info('修改废料库存成功')
    return ResponseUtil.success(msg='修改成功')


@scrap_inventory_controller.delete(
    '/{scrap_ids}',
    summary='删除废料库存',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:scrap:remove')],
)
@Log(title='废料库存', business_type=BusinessType.DELETE)
async def delete_scrap_inventory(
    request: Request,
    scrap_ids: Annotated[str, Path(description='废料库存ID列表')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    user_id = current_user.user.user_id if current_user and current_user.user else None
    await ScrapInventoryService.delete_services(query_db, DeleteScrapInventoryModel(ids=scrap_ids), user_id)
    logger.info('删除废料库存成功')
    return ResponseUtil.success(msg='删除成功')
