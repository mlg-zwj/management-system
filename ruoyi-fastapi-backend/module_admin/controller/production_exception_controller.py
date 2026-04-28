from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, ResponseBaseModel
from module_admin.entity.vo.production_exception_vo import (
    ProductionExceptionActionModel,
    ProductionExceptionListQueryModel,
    ProductionExceptionModel,
    ProductionExceptionSaveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.production_exception_service import ProductionExceptionService
from utils.log_util import logger
from utils.response_util import ResponseUtil

production_exception_controller = APIRouterPro(
    prefix='/production/exception',
    order_num=35,
    tags=['生产管理-异常管理'],
    dependencies=[PreAuthDependency()],
)


@production_exception_controller.get(
    '/list',
    summary='获取生产异常列表接口',
    description='用于获取生产异常管理列表',
    dependencies=[UserInterfaceAuthDependency('production:exception:list')],
)
async def get_production_exception_list(
    request: Request,
    query: Annotated[ProductionExceptionListQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProductionExceptionService.get_production_exception_list_services(query_db, query)
    logger.info('获取生产异常列表成功')
    return ResponseUtil.success(rows=rows)


@production_exception_controller.get(
    '/{exception_id}',
    summary='获取生产异常详情接口',
    description='用于获取生产异常详情',
    response_model=DynamicResponseModel[ProductionExceptionModel],
    dependencies=[UserInterfaceAuthDependency('production:exception:query')],
)
async def get_production_exception_detail(
    request: Request,
    exception_id: Annotated[int, Path(description='异常ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    data = await ProductionExceptionService.get_production_exception_detail_services(query_db, exception_id)
    logger.info('获取生产异常详情成功')
    return ResponseUtil.success(data=data)


@production_exception_controller.post(
    '',
    summary='新增生产异常接口',
    description='用于新增生产异常记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:exception:add')],
)
@Log(title='生产异常管理', business_type=BusinessType.INSERT)
async def add_production_exception(
    request: Request,
    payload: ProductionExceptionSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionExceptionService.add_production_exception_services(query_db, payload)
    logger.info('新增生产异常记录成功')
    return ResponseUtil.success(msg='上报成功', data=result)


@production_exception_controller.post(
    '/update',
    summary='处理生产异常接口',
    description='用于处理、更新或关闭生产异常记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:exception:handle')],
)
@Log(title='生产异常管理', business_type=BusinessType.UPDATE)
async def update_production_exception(
    request: Request,
    payload: ProductionExceptionActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionExceptionService.action_production_exception_services(
        query_db,
        payload,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('处理生产异常记录成功')
    return ResponseUtil.success(msg='处理成功', data=result)


@production_exception_controller.delete(
    '/{exception_ids}',
    summary='删除生产异常接口',
    description='用于删除生产异常记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:exception:handle')],
)
@Log(title='生产异常管理', business_type=BusinessType.DELETE)
async def delete_production_exception(
    request: Request,
    exception_ids: Annotated[str, Path(description='需要删除的异常记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ProductionExceptionService.delete_production_exception_services(query_db, exception_ids)
    logger.info('删除生产异常记录成功')
    return ResponseUtil.success(msg='删除成功')
