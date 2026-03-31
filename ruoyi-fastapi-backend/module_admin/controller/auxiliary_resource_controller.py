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
from module_admin.entity.vo.auxiliary_resource_vo import (
    AuxiliaryResourceModel,
    AuxiliaryResourcePageQueryModel,
    DeleteAuxiliaryResourceModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.auxiliary_resource_service import AuxiliaryResourceService
from utils.log_util import logger
from utils.response_util import ResponseUtil

auxiliary_resource_controller = APIRouterPro(
    prefix='/system/auxiliary-resource',
    order_num=15,
    tags=['设备管理-辅资源管理'],
    dependencies=[PreAuthDependency()],
)


@auxiliary_resource_controller.get(
    '/list',
    summary='查询辅资源列表',
    description='分页查询辅资源列表',
    response_model=PageResponseModel[AuxiliaryResourceModel],
    dependencies=[UserInterfaceAuthDependency('system:auxiliary:list')],
)
async def get_system_auxiliary_resource_list(
    request: Request,
    auxiliary_resource_page_query: Annotated[AuxiliaryResourcePageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    auxiliary_resource_page_query_result = await AuxiliaryResourceService.get_auxiliary_resource_list_services(
        query_db, auxiliary_resource_page_query, is_page=True
    )
    logger.info('查询辅资源列表成功')
    return ResponseUtil.success(model_content=auxiliary_resource_page_query_result)


@auxiliary_resource_controller.post(
    '',
    summary='新增辅资源',
    description='新增辅资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:auxiliary:add')],
)
@Log(title='辅资源管理', business_type=BusinessType.INSERT)
async def add_system_auxiliary_resource(
    request: Request,
    add_auxiliary_resource: AuxiliaryResourceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_auxiliary_resource.created_by = current_user.user.user_id
    add_auxiliary_resource.created_at = datetime.now()
    await AuxiliaryResourceService.add_auxiliary_resource_services(query_db, add_auxiliary_resource)
    logger.info('新增辅资源成功')
    return ResponseUtil.success(msg='新增成功')


@auxiliary_resource_controller.put(
    '',
    summary='修改辅资源',
    description='修改辅资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:auxiliary:edit')],
)
@Log(title='辅资源管理', business_type=BusinessType.UPDATE)
async def edit_system_auxiliary_resource(
    request: Request,
    edit_auxiliary_resource: AuxiliaryResourceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    edit_auxiliary_resource.updated_at = datetime.now()
    await AuxiliaryResourceService.edit_auxiliary_resource_services(query_db, edit_auxiliary_resource)
    logger.info('修改辅资源成功')
    return ResponseUtil.success(msg='修改成功')


@auxiliary_resource_controller.delete(
    '/{auxiliary_resource_ids}',
    summary='删除辅资源',
    description='删除辅资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:auxiliary:remove')],
)
@Log(title='辅资源管理', business_type=BusinessType.DELETE)
async def delete_system_auxiliary_resource(
    request: Request,
    auxiliary_resource_ids: Annotated[str, Path(description='辅资源ID串')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_auxiliary_resource = DeleteAuxiliaryResourceModel(ids=auxiliary_resource_ids)
    await AuxiliaryResourceService.delete_auxiliary_resource_services(query_db, delete_auxiliary_resource)
    logger.info('删除辅资源成功')
    return ResponseUtil.success(msg='删除成功')


@auxiliary_resource_controller.get(
    '/{auxiliary_resource_id}',
    summary='查询辅资源详情',
    description='根据ID查询辅资源详情',
    response_model=DynamicResponseModel[AuxiliaryResourceModel],
    dependencies=[UserInterfaceAuthDependency('system:auxiliary:query')],
)
async def query_detail_system_auxiliary_resource(
    request: Request,
    auxiliary_resource_id: Annotated[int, Path(description='辅资源ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_auxiliary_resource_result = await AuxiliaryResourceService.get_auxiliary_resource_detail_services(
        query_db, auxiliary_resource_id
    )
    logger.info(f'查询辅资源详情成功，auxiliary_resource_id={auxiliary_resource_id}')
    auxiliary_resource_model = (
        AuxiliaryResourceModel.model_validate(detail_auxiliary_resource_result)
        if detail_auxiliary_resource_result
        else None
    )
    return ResponseUtil.success(model_content=auxiliary_resource_model)
