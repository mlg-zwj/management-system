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
    ExceptionCenterQueryModel,
    PartStateQueryModel,
    ProductionExceptionActionModel,
    ProductionExceptionCreateRepairModel,
    ProductionExceptionListQueryModel,
    ProductionExceptionModel,
    ProductionExceptionSaveModel,
    ProductionExceptionSourceLineQueryModel,
    ProductionExceptionTraceQueryModel,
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


OUTSOURCE_EXCEPTION_LIST_PERMS = [
    'production:exception:list',
    'entrust:exception:list',
    'entrust:exception:our',
]
OUTSOURCE_EXCEPTION_QUERY_PERMS = [
    'production:exception:query',
    'production:exception:list',
    'entrust:exception:list',
    'entrust:exception:our',
]
OUTSOURCE_EXCEPTION_ADD_PERMS = [
    'production:exception:add',
    'entrust:exception:list',
    'entrust:exception:our',
]
OUTSOURCE_EXCEPTION_HANDLE_PERMS = [
    'production:exception:handle',
    'entrust:exception:our',
]


def _current_user_context(current_user: CurrentUserModel) -> dict:
    return {
        'current_user_id': current_user.user.user_id,
        'partner_id': current_user.user.partner_id,
        'role_keys': list(current_user.roles or []),
        'is_admin': bool(getattr(current_user.user, 'admin', False)),
    }


@production_exception_controller.get(
    '/list',
    summary='获取生产异常列表接口',
    description='用于获取生产异常管理列表',
    dependencies=[UserInterfaceAuthDependency(OUTSOURCE_EXCEPTION_LIST_PERMS)],
)
async def get_production_exception_list(
    request: Request,
    query: Annotated[ProductionExceptionListQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ctx = _current_user_context(current_user)
    rows = await ProductionExceptionService.get_production_exception_list_services(
        query_db,
        query,
        **ctx,
    )
    logger.info('获取生产异常列表成功')
    return ResponseUtil.success(rows=rows)


@production_exception_controller.get(
    '/center/list',
    summary='获取统一异常中心列表接口',
    description='用于获取统一异常中心聚合列表',
    dependencies=[UserInterfaceAuthDependency('production:exception:list')],
)
async def get_exception_center_list(
    request: Request,
    query: Annotated[ExceptionCenterQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProductionExceptionService.get_exception_center_list_services(query_db, query)
    logger.info('获取统一异常中心列表成功')
    return ResponseUtil.success(rows=rows)


@production_exception_controller.get(
    '/center/{exception_id}',
    summary='获取统一异常中心详情接口',
    description='用于获取统一异常中心详情',
    dependencies=[UserInterfaceAuthDependency('production:exception:query')],
)
async def get_exception_center_detail(
    request: Request,
    exception_id: Annotated[int, Path(description='异常ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    data = await ProductionExceptionService.get_exception_center_detail_services(query_db, exception_id)
    logger.info('获取统一异常中心详情成功')
    return ResponseUtil.success(data=data)


@production_exception_controller.get(
    '/trace/list',
    summary='获取异常留痕列表接口',
    description='用于按异常、项目、模具、零件或来源查询异常处理留痕',
    dependencies=[UserInterfaceAuthDependency('production:exception:list')],
)
async def get_exception_trace_list(
    request: Request,
    query: Annotated[ProductionExceptionTraceQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProductionExceptionService.get_exception_trace_list_services(query_db, query)
    logger.info('获取异常留痕列表成功')
    return ResponseUtil.success(rows=rows)


@production_exception_controller.get(
    '/part-state/query',
    summary='查询零件状态接口',
    description='根据项目号、模具号、零件号查询当前状态、异常命中与历史轨迹',
    dependencies=[UserInterfaceAuthDependency('production:exception:list')],
)
async def get_part_state(
    request: Request,
    query: Annotated[PartStateQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    data = await ProductionExceptionService.get_part_state_services(query_db, query)
    logger.info('查询零件状态成功')
    return ResponseUtil.success(data=data)


@production_exception_controller.get(
    '/source-lines',
    summary='查询异常源单明细接口',
    description='根据源单号、模具号、零件号查询可绑定的业务明细行',
    dependencies=[UserInterfaceAuthDependency('production:exception:list')],
)
async def get_exception_source_lines(
    request: Request,
    query: Annotated[ProductionExceptionSourceLineQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    data = await ProductionExceptionService.get_source_lines_services(query_db, query)
    logger.info('查询异常源单明细成功')
    return ResponseUtil.success(data=data)


@production_exception_controller.get(
    '/{exception_id}',
    summary='获取生产异常详情接口',
    description='用于获取生产异常详情',
    response_model=DynamicResponseModel[ProductionExceptionModel],
    dependencies=[UserInterfaceAuthDependency(OUTSOURCE_EXCEPTION_QUERY_PERMS)],
)
async def get_production_exception_detail(
    request: Request,
    exception_id: Annotated[int, Path(description='异常ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ctx = _current_user_context(current_user)
    data = await ProductionExceptionService.get_production_exception_detail_services(
        query_db,
        exception_id,
        **ctx,
    )
    logger.info('获取生产异常详情成功')
    return ResponseUtil.success(data=data)


@production_exception_controller.post(
    '',
    summary='新增生产异常接口',
    description='用于新增生产异常记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency(OUTSOURCE_EXCEPTION_ADD_PERMS)],
)
@Log(title='生产异常管理', business_type=BusinessType.INSERT)
async def add_production_exception(
    request: Request,
    payload: ProductionExceptionSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ctx = _current_user_context(current_user)
    result = await ProductionExceptionService.add_production_exception_services(
        query_db,
        payload,
        current_user_id=ctx['current_user_id'],
        partner_id=ctx['partner_id'],
    )
    logger.info('新增生产异常记录成功')
    return ResponseUtil.success(msg='上报成功', data=result)


@production_exception_controller.post(
    '/update',
    summary='处理生产异常接口',
    description='用于处理、更新或关闭生产异常记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency(OUTSOURCE_EXCEPTION_HANDLE_PERMS)],
)
@Log(title='生产异常管理', business_type=BusinessType.UPDATE)
async def update_production_exception(
    request: Request,
    payload: ProductionExceptionActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ctx = _current_user_context(current_user)
    result = await ProductionExceptionService.action_production_exception_services(
        query_db,
        payload,
        current_user.user.nick_name or current_user.user.user_name,
        **ctx,
    )
    logger.info('处理生产异常记录成功')
    return ResponseUtil.success(msg='处理成功', data=result)


@production_exception_controller.post(
    '/{exception_id}/create-repair-order',
    summary='Create repair order from exception',
    description='Create a repair order from a production exception and link them together',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:exception:handle')],
)
@Log(title='Production exception management', business_type=BusinessType.INSERT)
async def create_repair_order_from_exception(
    request: Request,
    exception_id: Annotated[int, Path(description='Exception ID')],
    payload: ProductionExceptionCreateRepairModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionExceptionService.create_repair_order_from_exception_services(
        query_db,
        exception_id,
        payload,
        current_user.user.nick_name or current_user.user.user_name,
        current_user.user.user_id,
        current_user.user.dept_id,
        bool(current_user.user.admin),
    )
    logger.info('Create repair order from exception succeeded')
    return ResponseUtil.success(msg='Repair order created', data=result)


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
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ctx = _current_user_context(current_user)
    await ProductionExceptionService.delete_production_exception_services(
        query_db,
        exception_ids,
        **ctx,
    )
    logger.info('删除生产异常记录成功')
    return ResponseUtil.success(msg='删除成功')
