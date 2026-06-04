from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.collaboration_auth import CollaborationAuthDependency, CollaborationCurrentUserDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from pydantic import BaseModel


class _DictResult(BaseModel):
    """通用dict结果占位模型，用于 DynamicResponseModel 泛型"""
    model_config = {'extra': 'allow'}


from module_admin.entity.vo.part_inventory_vo import (
    DeletePartInventoryModel,
    OutsourceCompleteInboundModel,
    OutsourceOutboundTaskModel,
    OutsourceStartModel,
    PartInventoryModel,
    PartInventoryOutboundModel,
    PartInventoryOutboundPageQueryModel,
    PartInventoryPageQueryModel,
    ProductionFinishedInboundModel,
    SemiFinishedStartProductionModel,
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

part_inventory_collaboration_controller = APIRouterPro(
    prefix='/warehouse/partInventory',
    order_num=24,
    tags=['Warehouse Management - Part Inventory Collaboration'],
    dependencies=[CollaborationAuthDependency()],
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


@part_inventory_collaboration_controller.post(
    '/semi-finished/outsource-start',
    summary='Transfer virtual inventory to semi-finished inventory for outsource start',
    response_model=DynamicResponseModel[_DictResult],
)
async def outsource_start_transfer(
    request: Request,
    data: OutsourceStartModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.outsource_start_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/outsource/outbound-task',
    summary='Handle outsource outbound task by outbound source type',
    response_model=DynamicResponseModel[_DictResult],
)
async def outsource_outbound_task(
    request: Request,
    data: OutsourceOutboundTaskModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.outsource_outbound_task_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/outsource/complete-inbound',
    summary='Create outsource complete inbound inventory',
    response_model=DynamicResponseModel[_DictResult],
)
async def outsource_complete_inbound(
    request: Request,
    data: OutsourceCompleteInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.outsource_complete_inbound_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/production/finished-inbound',
    summary='Create production finished inventory inbound',
    response_model=DynamicResponseModel[_DictResult],
)
async def production_finished_inbound(
    request: Request,
    data: ProductionFinishedInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.production_finished_inbound_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/semi-finished/start-production',
    summary='Transfer semi-finished inventory to virtual production inventory',
    response_model=DynamicResponseModel[_DictResult],
)
async def semi_finished_start_production(
    request: Request,
    data: SemiFinishedStartProductionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.semi_finished_start_production_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.get(
    '/semi-finished/outbound/list',
    summary='Get semi-finished outbound order list',
    response_model=PageResponseModel[PartInventoryOutboundModel],
)
async def get_semi_finished_outbound_list(
    request: Request,
    query: Annotated[PartInventoryOutboundPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartInventoryService.get_outbound_list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@part_inventory_collaboration_controller.get(
    '/semi-finished/outbound/{outbound_id}',
    summary='Get semi-finished outbound order detail',
    response_model=DynamicResponseModel[PartInventoryOutboundModel],
)
async def get_semi_finished_outbound_detail(
    request: Request,
    outbound_id: Annotated[int, Path(description='Outbound order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartInventoryService.get_outbound_detail_services(query_db, outbound_id)
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/semi-finished/outbound',
    summary='Create semi-finished outbound order',
    response_model=DynamicResponseModel[_DictResult],
)
async def create_semi_finished_outbound(
    request: Request,
    data: PartInventoryOutboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.create_outbound_services(
        query_db,
        data,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/semi-finished/outbound/{outbound_id}/confirm',
    summary='Confirm semi-finished outbound order',
    response_model=DynamicResponseModel[_DictResult],
)
async def confirm_semi_finished_outbound(
    request: Request,
    outbound_id: Annotated[int, Path(description='Outbound order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.confirm_outbound_services(
        query_db,
        outbound_id,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/semi-finished/outbound/{outbound_id}/callback-retry',
    summary='Retry semi-finished outbound callback',
    response_model=DynamicResponseModel[_DictResult],
)
async def retry_semi_finished_outbound_callback(
    request: Request,
    outbound_id: Annotated[int, Path(description='Outbound order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.retry_outbound_callback_services(
        query_db,
        outbound_id,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)


@part_inventory_collaboration_controller.post(
    '/callback/flow/{flow_id}/retry',
    summary='Retry collaboration callback by inventory flow',
    response_model=DynamicResponseModel[_DictResult],
)
async def retry_flow_callback(
    request: Request,
    flow_id: Annotated[int, Path(description='Part inventory flow ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await PartInventoryService.retry_flow_callback_services(
        query_db,
        flow_id,
        current_user.user.user_id,
    )
    return ResponseUtil.success(data=result)
