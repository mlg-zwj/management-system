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
from module_admin.entity.vo.part_check_vo import (
    PartCheckRecordModel,
    PartCheckRecordPageQueryModel,
    PartCheckDetailPageQueryModel,
    DeletePartCheckRecordModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.part_check_service import PartCheckService
from utils.log_util import logger
from utils.response_util import ResponseUtil

part_check_controller = APIRouterPro(
    prefix='/part/check', order_num=25, tags=['生产管理-零件齐套检查'], dependencies=[PreAuthDependency()]
)


@part_check_controller.get(
    '/record/list',
    summary='获取零件齐套检查记录分页列表接口',
    description='用于获取零件齐套检查记录分页列表',
    response_model=PageResponseModel[PartCheckRecordModel],
    dependencies=[UserInterfaceAuthDependency('part:check:list')],
)
async def get_record_list(
    request: Request,
    query_object: Annotated[PartCheckRecordPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    record_list_result = await PartCheckService.get_record_list_services(query_db, query_object, is_page=True)
    logger.info('获取零件齐套检查记录列表成功')
    return ResponseUtil.success(model_content=record_list_result)


@part_check_controller.get(
    '/detail/list',
    summary='获取零件齐套检查明细列表接口',
    description='用于获取零件齐套检查明细列表',
    response_model=PageResponseModel,
    dependencies=[UserInterfaceAuthDependency('part:check:list')],
)
async def get_detail_list(
    request: Request,
    query_object: Annotated[PartCheckDetailPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    detail_list_result = await PartCheckService.get_detail_list_services(query_db, query_object, is_page=True)
    logger.info('获取零件齐套检查明细列表成功')
    return ResponseUtil.success(model_content=detail_list_result)


@part_check_controller.get(
    '/record/{record_id}',
    summary='获取零件齐套检查记录详情接口',
    description='用于获取指定零件齐套检查记录的详情信息',
    response_model=DynamicResponseModel[PartCheckRecordModel],
    dependencies=[UserInterfaceAuthDependency('part:check:query')],
)
async def query_record_detail(
    request: Request,
    record_id: Annotated[int, Path(description='检查记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    record = await PartCheckService.get_record_detail_services(query_db, record_id)
    logger.info('获取零件齐套检查记录详情成功')
    return ResponseUtil.success(data=record)


@part_check_controller.post(
    '/execute/{mold_id}',
    summary='执行零件齐套检查接口',
    description='用于执行零件齐套检查',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('part:check:add')],
)
@Log(title='零件齐套检查', business_type=BusinessType.INSERT)
async def execute_check(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    record = await PartCheckService.check_part_complete_services(
        query_db, mold_id, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('执行零件齐套检查成功')
    return ResponseUtil.success(msg='检查完成', data={'record_id': record.id, 'check_no': record.check_no})


@part_check_controller.delete(
    '/{record_ids}',
    summary='删除零件齐套检查记录接口',
    description='用于删除零件齐套检查记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('part:check:remove')],
)
@Log(title='零件齐套检查', business_type=BusinessType.DELETE)
async def delete_record(
    request: Request,
    record_ids: Annotated[str, Path(description='需要删除的检查记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_record = DeletePartCheckRecordModel(ids=record_ids)
    await PartCheckService.delete_record_services(query_db, delete_record)
    logger.info('删除零件齐套检查记录成功')
    return ResponseUtil.success(msg='删除成功')
