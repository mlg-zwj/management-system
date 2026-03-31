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
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.do.equipment_time_window_do import EquipmentTimeWindow
from module_admin.entity.vo.equipment_time_window_vo import (
    EquipmentTimeWindowModel,
    EquipmentTimeWindowPageQueryModel,
    DeleteEquipmentTimeWindowModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.equipment_time_window_service import EquipmentTimeWindowService
from utils.log_util import logger
from utils.response_util import ResponseUtil

equipment_time_window_controller = APIRouterPro(
    prefix='/system/equipmentTimeWindow', order_num=100, tags=['系统管理-设备可用时间窗'], dependencies=[PreAuthDependency()]
)


@equipment_time_window_controller.get(
    '/list',
    summary='获取设备可用时间窗列表接口',
    description='用于获取设备可用时间窗列表',
    response_model=PageResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:list')],
)
async def get_equipment_time_window_list(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    equipment_id: Annotated[int | None, Query(description='设备ID')] = None,
    weekday: Annotated[int | None, Query(description='星期几')] = None,
    time_window_type: Annotated[str | None, Query(description='时间窗类型')] = None,
    page_num: Annotated[int, Query(description='当前页码')] = 1,
    page_size: Annotated[int, Query(description='每页记录数')] = 10
) -> Response:
    query_object = EquipmentTimeWindowPageQueryModel(
        equipment_id=equipment_id,
        weekday=weekday,
        time_window_type=time_window_type,
        page_num=page_num,
        page_size=page_size
    )
    result = await EquipmentTimeWindowService.get_equipment_time_window_list_services(query_db, query_object, is_page=True)
    return ResponseUtil.success(result)


@equipment_time_window_controller.get(
    '/{equipment_time_window_id}',
    summary='获取设备可用时间窗详情接口',
    description='用于获取设备可用时间窗详情',
    response_model=DataResponseModel[EquipmentTimeWindowModel],
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:query')],
)
async def get_equipment_time_window_detail(
    request: Request,
    equipment_time_window_id: Annotated[int, Path(description='设备可用时间窗ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    equipment_time_window = await EquipmentTimeWindowService.get_equipment_time_window_detail_services(query_db, equipment_time_window_id)
    if not equipment_time_window:
        return ResponseUtil.failure(msg='设备可用时间窗不存在')
    return ResponseUtil.success(model_content=EquipmentTimeWindowModel.model_validate(equipment_time_window))


@equipment_time_window_controller.post(
    '',
    summary='新增设备可用时间窗接口',
    description='用于新增设备可用时间窗',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:add')],
)
@Log(title='设备可用时间窗', business_type=BusinessType.INSERT)
async def add_equipment_time_window(
    request: Request,
    add_equipment_time_window: EquipmentTimeWindowModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_equipment_time_window.created_by = current_user.user.user_id
    await EquipmentTimeWindowService.add_equipment_time_window_services(query_db, add_equipment_time_window)
    logger.info('新增设备可用时间窗成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_time_window_controller.post(
    '/batch',
    summary='批量新增设备可用时间窗接口',
    description='用于批量新增设备可用时间窗',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:add')],
)
@Log(title='设备可用时间窗', business_type=BusinessType.INSERT)
async def batch_add_equipment_time_window(
    request: Request,
    items: list[EquipmentTimeWindowModel],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    for item in items:
        item.created_by = current_user.user.user_id
    await EquipmentTimeWindowService.batch_add_equipment_time_window_services(query_db, items)
    logger.info('批量新增设备可用时间窗成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_time_window_controller.put(
    '',
    summary='编辑设备可用时间窗接口',
    description='用于编辑设备可用时间窗',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:edit')],
)
@Log(title='设备可用时间窗', business_type=BusinessType.UPDATE)
async def edit_equipment_time_window(
    request: Request,
    edit_equipment_time_window: EquipmentTimeWindowModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_equipment_time_window.updated_by = current_user.user.user_id
    await EquipmentTimeWindowService.edit_equipment_time_window_services(query_db, edit_equipment_time_window)
    logger.info('编辑设备可用时间窗成功')
    return ResponseUtil.success(msg='修改成功')


@equipment_time_window_controller.delete(
    '/{equipment_time_window_ids}',
    summary='删除设备可用时间窗接口',
    description='用于删除设备可用时间窗',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:remove')],
)
@Log(title='设备可用时间窗', business_type=BusinessType.DELETE)
async def delete_equipment_time_window(
    request: Request,
    equipment_time_window_ids: Annotated[str, Path(description='需要删除的设备可用时间窗ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    delete_equipment_time_window = DeleteEquipmentTimeWindowModel(ids=equipment_time_window_ids)
    await EquipmentTimeWindowService.delete_equipment_time_window_services(query_db, delete_equipment_time_window)
    logger.info('删除设备可用时间窗成功')
    return ResponseUtil.success(msg='删除成功')


@equipment_time_window_controller.get(
    '/byEquipment/{equipment_id}',
    summary='根据设备ID获取可用时间窗列表',
    description='用于获取指定设备的所有可用时间窗',
    response_model=DataResponseModel[list[EquipmentTimeWindowModel]],
    dependencies=[UserInterfaceAuthDependency('system:equipmentTimeWindow:list')],
)
async def get_time_windows_by_equipment(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    items = await EquipmentTimeWindowService.get_time_windows_by_equipment_id_services(query_db, equipment_id)
    return ResponseUtil.success(data=[EquipmentTimeWindowModel.model_validate(item).model_dump(by_alias=True) for item in items])
