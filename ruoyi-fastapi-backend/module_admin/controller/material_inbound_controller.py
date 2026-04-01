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
from module_admin.entity.vo.material_inbound_vo import (
    MaterialInboundModel,
    MaterialInboundPageQueryModel,
    DeleteMaterialInboundModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_inbound_service import MaterialInboundService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_inbound_controller = APIRouterPro(
    prefix='/material/inbound', order_num=22, tags=['仓储管理-物料入库'], dependencies=[PreAuthDependency()]
)


@material_inbound_controller.get(
    '/list',
    summary='获取物料入库分页列表接口',
    description='用于获取物料入库分页列表',
    response_model=PageResponseModel[MaterialInboundModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:list')],
)
async def get_material_inbound_list(
    request: Request,
    material_inbound_page_query: Annotated[MaterialInboundPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_inbound_page_query_result = await MaterialInboundService.get_material_inbound_list_services(
        query_db, material_inbound_page_query, is_page=True
    )
    logger.info('获取物料入库列表成功')
    return ResponseUtil.success(model_content=material_inbound_page_query_result)


@material_inbound_controller.post(
    '',
    summary='新增物料入库接口',
    description='用于新增物料入库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:add')],
)
@Log(title='物料入库', business_type=BusinessType.INSERT)
async def add_material_inbound(
    request: Request,
    add_material_inbound: MaterialInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_material_inbound.created_by = current_user.user.user_id
    add_material_inbound.created_at = datetime.now()
    await MaterialInboundService.add_material_inbound_services(query_db, add_material_inbound)
    logger.info('新增物料入库成功')
    return ResponseUtil.success(msg='新增成功')


@material_inbound_controller.put(
    '',
    summary='编辑物料入库接口',
    description='用于编辑物料入库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:edit')],
)
@Log(title='物料入库', business_type=BusinessType.UPDATE)
async def edit_material_inbound(
    request: Request,
    edit_material_inbound: MaterialInboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_material_inbound.updated_at = datetime.now()
    edit_material_inbound.updated_by = current_user.user.user_id
    await MaterialInboundService.edit_material_inbound_services(query_db, edit_material_inbound)
    logger.info('编辑物料入库成功')
    return ResponseUtil.success(msg='修改成功')


@material_inbound_controller.delete(
    '/{material_inbound_ids}',
    summary='删除物料入库接口',
    description='用于删除物料入库',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:remove')],
)
@Log(title='物料入库', business_type=BusinessType.DELETE)
async def delete_material_inbound(
    request: Request,
    material_inbound_ids: Annotated[str, Path(description='需要删除的物料入库ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_material_inbound = DeleteMaterialInboundModel(ids=material_inbound_ids)
    await MaterialInboundService.delete_material_inbound_services(query_db, delete_material_inbound)
    logger.info('删除物料入库成功')
    return ResponseUtil.success(msg='删除成功')


@material_inbound_controller.get(
    '/{material_inbound_id}',
    summary='获取物料入库详情接口',
    description='用于获取指定物料入库的详情信息',
    response_model=DynamicResponseModel[MaterialInboundModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:query')],
)
async def query_detail_material_inbound(
    request: Request,
    material_inbound_id: Annotated[int, Path(description='物料入库ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_inbound = await MaterialInboundService.get_material_inbound_with_detail_services(query_db, material_inbound_id)
    logger.info('获取物料入库详情成功')
    return ResponseUtil.success(data=material_inbound)
