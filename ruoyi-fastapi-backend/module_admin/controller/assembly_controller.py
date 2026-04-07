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
from module_admin.entity.vo.assembly_vo import (
    AssemblyActionModel,
    AssemblyModel,
    AssemblyPageQueryModel,
    DeleteAssemblyModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.assembly_service import AssemblyService
from utils.log_util import logger
from utils.response_util import ResponseUtil

assembly_controller = APIRouterPro(
    prefix='/system/assembly', order_num=12, tags=['数据管理-组装管理'], dependencies=[PreAuthDependency()]
)


@assembly_controller.get(
    '/list',
    summary='获取组装分页列表接口',
    description='用于获取组装分页列表',
    response_model=PageResponseModel[AssemblyModel],
    dependencies=[UserInterfaceAuthDependency('system:assembly:list')],
)
async def get_system_assembly_list(
    request: Request,
    assembly_page_query: Annotated[AssemblyPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    assembly_page_query_result = await AssemblyService.get_assembly_list_services(
        query_db, assembly_page_query, is_page=True
    )
    logger.info('获取组装列表成功')
    return ResponseUtil.success(model_content=assembly_page_query_result)


@assembly_controller.post(
    '',
    summary='新增组装接口',
    description='用于新增组装',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:add')],
)
@Log(title='组装管理', business_type=BusinessType.INSERT)
async def add_system_assembly(
    request: Request,
    add_assembly: AssemblyModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_assembly.created_by = current_user.user.user_id
    add_assembly.created_at = datetime.now()
    await AssemblyService.add_assembly_services(query_db, add_assembly, current_user.user.nick_name)
    logger.info('新增组装成功')
    return ResponseUtil.success(msg='新增成功')


@assembly_controller.put(
    '',
    summary='编辑组装接口',
    description='用于编辑组装',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:edit')],
)
@Log(title='组装管理', business_type=BusinessType.UPDATE)
async def edit_system_assembly(
    request: Request,
    edit_assembly: AssemblyModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_assembly.updated_at = datetime.now()
    edit_assembly.updated_by = current_user.user.user_id
    await AssemblyService.edit_assembly_services(query_db, edit_assembly)
    logger.info('编辑组装成功')
    return ResponseUtil.success(msg='修改成功')


@assembly_controller.delete(
    '/{assembly_ids}',
    summary='删除组装接口',
    description='用于删除组装',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:remove')],
)
@Log(title='组装管理', business_type=BusinessType.DELETE)
async def delete_system_assembly(
    request: Request,
    assembly_ids: Annotated[str, Path(description='需要删除的组装ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_assembly = DeleteAssemblyModel(ids=assembly_ids)
    await AssemblyService.delete_assembly_services(query_db, delete_assembly)
    logger.info('删除组装成功')
    return ResponseUtil.success(msg='删除成功')


@assembly_controller.get(
    '/{assembly_id}',
    summary='获取组装详情接口',
    description='用于获取指定组装的详情信息',
    response_model=DynamicResponseModel[AssemblyModel],
    dependencies=[UserInterfaceAuthDependency('system:assembly:query')],
)
async def query_detail_system_assembly(
    request: Request,
    assembly_id: Annotated[int, Path(description='组装ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    assembly = await AssemblyService.get_assembly_detail_services(query_db, assembly_id)
    logger.info('获取组装详情成功')
    return ResponseUtil.success(data=assembly)


@assembly_controller.put(
    '/{assembly_id}/start',
    summary='å¼€å§‹ç»„è£…æŽ¥å£',
    description='ç”¨äºŽå¼€å§‹ç»„è£…',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:execute')],
)
@Log(title='ç»„è£…ç®¡ç†', business_type=BusinessType.UPDATE)
async def start_system_assembly(
    request: Request,
    assembly_id: Annotated[int, Path(description='ç»„è£…ID')],
    action_model: AssemblyActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await AssemblyService.start_assembly_services(query_db, assembly_id, action_model, current_user.user.nick_name)
    logger.info('å¼€å§‹ç»„è£…æˆåŠŸ')
    return ResponseUtil.success(msg='æ“ä½œæˆåŠŸ')


@assembly_controller.put(
    '/{assembly_id}/complete',
    summary='å®Œæˆç»„è£…æŽ¥å£',
    description='ç”¨äºŽå®Œæˆç»„è£…',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:execute')],
)
@Log(title='ç»„è£…ç®¡ç†', business_type=BusinessType.UPDATE)
async def complete_system_assembly(
    request: Request,
    assembly_id: Annotated[int, Path(description='ç»„è£…ID')],
    action_model: AssemblyActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await AssemblyService.complete_assembly_services(query_db, assembly_id, action_model, current_user.user.nick_name)
    logger.info('å®Œæˆç»„è£…æˆåŠŸ')
    return ResponseUtil.success(msg='æ“ä½œæˆåŠŸ')


@assembly_controller.put(
    '/{assembly_id}/cancel',
    summary='ä¸­æ–­ç»„è£…æŽ¥å£',
    description='ç”¨äºŽä¸­æ–­ç»„è£…',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:assembly:execute')],
)
@Log(title='ç»„è£…ç®¡ç†', business_type=BusinessType.UPDATE)
async def cancel_system_assembly(
    request: Request,
    assembly_id: Annotated[int, Path(description='ç»„è£…ID')],
    action_model: AssemblyActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await AssemblyService.cancel_assembly_services(query_db, assembly_id, action_model, current_user.user.nick_name)
    logger.info('ä¸­æ–­ç»„è£…æˆåŠŸ')
    return ResponseUtil.success(msg='æ“ä½œæˆåŠŸ')
