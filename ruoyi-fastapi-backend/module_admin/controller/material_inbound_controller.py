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
from module_admin.entity.vo.material_inbound_vo import (
    DeleteMaterialInboundModel,
    MaterialInboundModel,
    MaterialInboundPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_inbound_service import MaterialInboundService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_inbound_controller = APIRouterPro(
    prefix='/material/inbound',
    order_num=22,
    tags=['Warehouse Management - Material Inbound'],
    dependencies=[PreAuthDependency()],
)


@material_inbound_controller.get(
    '/list',
    summary='Get material inbound list',
    description='Get paginated material inbound list',
    response_model=PageResponseModel[MaterialInboundModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:list')],
)
async def get_material_inbound_list(
    request: Request,
    material_inbound_page_query: Annotated[MaterialInboundPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    material_inbound_page_query_result = await MaterialInboundService.get_material_inbound_list_services(
        query_db, material_inbound_page_query, is_page=True
    )
    logger.info('Get material inbound list successfully')
    return ResponseUtil.success(model_content=material_inbound_page_query_result)


@material_inbound_controller.post(
    '',
    summary='Create material inbound',
    description='Create a new material inbound record',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:add')],
)
@Log(title='Material Inbound', business_type=BusinessType.INSERT)
async def add_material_inbound(
    request: Request,
    add_material_inbound: MaterialInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_material_inbound.created_by = current_user.user.user_id
    add_material_inbound.created_at = datetime.now()
    await MaterialInboundService.add_material_inbound_services(
        query_db,
        add_material_inbound,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None) or str(current_user.user.user_id),
    )
    logger.info('Create material inbound successfully')
    return ResponseUtil.success(msg='新增成功')


@material_inbound_controller.put(
    '',
    summary='Update material inbound',
    description='Update an existing material inbound record',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:edit')],
)
@Log(title='Material Inbound', business_type=BusinessType.UPDATE)
async def edit_material_inbound(
    request: Request,
    edit_material_inbound: MaterialInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_material_inbound.updated_at = datetime.now()
    edit_material_inbound.updated_by = current_user.user.user_id
    await MaterialInboundService.edit_material_inbound_services(query_db, edit_material_inbound)
    logger.info('Update material inbound successfully')
    return ResponseUtil.success(msg='修改成功')


@material_inbound_controller.delete(
    '/{material_inbound_ids}',
    summary='Delete material inbound',
    description='Delete material inbound by ids',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:remove')],
)
@Log(title='Material Inbound', business_type=BusinessType.DELETE)
async def delete_material_inbound(
    request: Request,
    material_inbound_ids: Annotated[str, Path(description='Material inbound IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_material_inbound = DeleteMaterialInboundModel(ids=material_inbound_ids)
    await MaterialInboundService.delete_material_inbound_services(query_db, delete_material_inbound)
    logger.info('Delete material inbound successfully')
    return ResponseUtil.success(msg='删除成功')


@material_inbound_controller.get(
    '/{material_inbound_id}',
    summary='Get material inbound detail',
    description='Get material inbound detail by id',
    response_model=DynamicResponseModel[MaterialInboundModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:query')],
)
async def query_detail_material_inbound(
    request: Request,
    material_inbound_id: Annotated[int, Path(description='Material inbound ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    material_inbound = await MaterialInboundService.get_material_inbound_with_detail_services(query_db, material_inbound_id)
    logger.info('Get material inbound detail successfully')
    return ResponseUtil.success(data=material_inbound)


@material_inbound_controller.put(
    '/{material_inbound_id}/confirm',
    summary='Confirm material inbound',
    description='Confirm a qualified material inbound record',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:edit')],
)
@Log(title='Material Inbound', business_type=BusinessType.UPDATE)
async def confirm_material_inbound(
    request: Request,
    material_inbound_id: Annotated[int, Path(description='Material inbound ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MaterialInboundService.confirm_material_inbound_services(
        query_db,
        material_inbound_id,
        current_user.user.user_id,
        current_user.user.nick_name,
    )
    logger.info('Confirm material inbound successfully')
    return ResponseUtil.success(msg='确认成功')
