from datetime import date
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.data_scope import DataScopeDependency
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.entity.vo.user_work_time_vo import (
    DeleteUserWorkTimeModel,
    UserWorkTimeModel,
    UserWorkTimePageQueryModel,
)
from module_admin.service.user_service import UserService
from module_admin.service.user_work_time_service import UserWorkTimeService
from utils.log_util import logger
from utils.response_util import ResponseUtil

user_work_time_controller = APIRouterPro(
    prefix='/system/userWorkTime', order_num=101, tags=['系统管理-人员工作时间'], dependencies=[PreAuthDependency()]
)


@user_work_time_controller.get(
    '/list',
    summary='获取人员工作时间列表接口',
    description='用于获取人员工作时间列表',
    response_model=PageResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:user:query')],
)
async def get_user_work_time_list(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    user_id: Annotated[int | None, Query(description='用户ID')] = None,
    begin_date: Annotated[date | None, Query(description='开始日期')] = None,
    end_date: Annotated[date | None, Query(description='结束日期')] = None,
    status: Annotated[str | None, Query(description='状态')] = None,
    page_num: Annotated[int, Query(description='当前页码')] = 1,
    page_size: Annotated[int, Query(description='每页记录数')] = 10,
) -> Response:
    if user_id and current_user and not current_user.user.admin:
        await UserService.check_user_data_scope_services(query_db, user_id, data_scope_sql)
    query_object = UserWorkTimePageQueryModel(
        user_id=user_id,
        begin_date=begin_date,
        end_date=end_date,
        status=status,
        page_num=page_num,
        page_size=page_size,
    )
    result = await UserWorkTimeService.get_user_work_time_list_services(query_db, query_object, is_page=True)
    return ResponseUtil.success(result)


@user_work_time_controller.get(
    '/byUser/{user_id}',
    summary='根据用户ID获取人员工作时间列表',
    description='用于获取指定用户的工作时间列表',
    response_model=DataResponseModel[list[UserWorkTimeModel]],
    dependencies=[UserInterfaceAuthDependency('system:user:query')],
)
async def get_user_work_time_by_user(
    request: Request,
    user_id: Annotated[int, Path(description='用户ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    if not current_user.user.admin:
        await UserService.check_user_data_scope_services(query_db, user_id, data_scope_sql)
    items = await UserWorkTimeService.get_user_work_time_list_by_user_id_services(query_db, user_id)
    return ResponseUtil.success(data=[UserWorkTimeModel.model_validate(item).model_dump(by_alias=True) for item in items])


@user_work_time_controller.get(
    '/{work_time_id}',
    summary='获取人员工作时间详情接口',
    description='用于获取人员工作时间详情',
    response_model=DataResponseModel[UserWorkTimeModel],
    dependencies=[UserInterfaceAuthDependency('system:user:query')],
)
async def get_user_work_time_detail(
    request: Request,
    work_time_id: Annotated[int, Path(description='人员工作时间ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    user_work_time = await UserWorkTimeService.get_user_work_time_detail_services(query_db, work_time_id)
    if not user_work_time:
        return ResponseUtil.failure(msg='人员工作时间不存在')
    if not current_user.user.admin:
        await UserService.check_user_data_scope_services(query_db, int(user_work_time.user_id), data_scope_sql)
    return ResponseUtil.success(model_content=UserWorkTimeModel.model_validate(user_work_time))


@user_work_time_controller.post(
    '',
    summary='新增人员工作时间接口',
    description='用于新增人员工作时间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:user:edit')],
)
@Log(title='人员工作时间', business_type=BusinessType.INSERT)
async def add_user_work_time(
    request: Request,
    add_user_work_time: UserWorkTimeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    if not current_user.user.admin:
        await UserService.check_user_data_scope_services(query_db, int(add_user_work_time.user_id), data_scope_sql)
    add_user_work_time.created_by = current_user.user.user_id
    await UserWorkTimeService.add_user_work_time_services(query_db, add_user_work_time)
    logger.info('新增人员工作时间成功')
    return ResponseUtil.success(msg='新增成功')


@user_work_time_controller.put(
    '',
    summary='编辑人员工作时间接口',
    description='用于编辑人员工作时间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:user:edit')],
)
@Log(title='人员工作时间', business_type=BusinessType.UPDATE)
async def edit_user_work_time(
    request: Request,
    edit_user_work_time: UserWorkTimeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    target_user_id = edit_user_work_time.user_id
    if target_user_id is None and edit_user_work_time.id is not None:
        existed = await UserWorkTimeService.get_user_work_time_detail_services(query_db, int(edit_user_work_time.id))
        target_user_id = int(existed.user_id) if existed else None
    if target_user_id and not current_user.user.admin:
        await UserService.check_user_data_scope_services(query_db, int(target_user_id), data_scope_sql)
    edit_user_work_time.updated_by = current_user.user.user_id
    await UserWorkTimeService.edit_user_work_time_services(query_db, edit_user_work_time)
    logger.info('编辑人员工作时间成功')
    return ResponseUtil.success(msg='修改成功')


@user_work_time_controller.delete(
    '/{work_time_ids}',
    summary='删除人员工作时间接口',
    description='用于删除人员工作时间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:user:edit')],
)
@Log(title='人员工作时间', business_type=BusinessType.DELETE)
async def delete_user_work_time(
    request: Request,
    work_time_ids: Annotated[str, Path(description='需要删除的人员工作时间ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data_scope_sql: Annotated[ColumnElement, DataScopeDependency(SysUser)],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    if not current_user.user.admin:
        work_time_id_list = work_time_ids.split(',') if work_time_ids else []
        for work_time_id in work_time_id_list:
            existed = await UserWorkTimeService.get_user_work_time_detail_services(query_db, int(work_time_id))
            if existed:
                await UserService.check_user_data_scope_services(query_db, int(existed.user_id), data_scope_sql)
    await UserWorkTimeService.delete_user_work_time_services(query_db, DeleteUserWorkTimeModel(ids=work_time_ids))
    logger.info('删除人员工作时间成功')
    return ResponseUtil.success(msg='删除成功')
