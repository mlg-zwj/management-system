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
from module_admin.entity.do.equipment_unavailable_do import EquipmentUnavailable
from module_admin.entity.vo.equipment_unavailable_vo import (
    EquipmentUnavailableModel,
    EquipmentUnavailablePageQueryModel,
    DeleteEquipmentUnavailableModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.equipment_unavailable_service import EquipmentUnavailableService
from utils.log_util import logger
from utils.response_util import ResponseUtil

equipment_unavailable_controller = APIRouterPro(
    prefix='/system/equipmentUnavailable', order_num=100, tags=['系统管理-设备不可用区间'], dependencies=[PreAuthDependency()]
)


@equipment_unavailable_controller.get(
    '/list',
    summary='获取设备不可用区间列表接口',
    description='用于获取设备不可用区间列表',
    response_model=PageResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:list')],
)
async def get_equipment_unavailable_list(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    equipment_id: Annotated[int | None, Query(description='设备ID')] = None,
    type: Annotated[str | None, Query(description='不可用类型')] = None,
    status: Annotated[str | None, Query(description='状态')] = None,
    page_num: Annotated[int, Query(description='当前页码')] = 1,
    page_size: Annotated[int, Query(description='每页记录数')] = 10,
) -> Response:
    query_object = EquipmentUnavailablePageQueryModel(
        equipment_id=equipment_id,
        type=type,
        status=status,
        page_num=page_num,
        page_size=page_size,
    )
    result = await EquipmentUnavailableService.get_equipment_unavailable_list_services(query_db, query_object, is_page=True)
    return ResponseUtil.success(model_content=result)


@equipment_unavailable_controller.get(
    '/{equipment_unavailable_id}',
    summary='获取设备不可用区间详情接口',
    description='用于获取设备不可用区间详情',
    response_model=DataResponseModel[EquipmentUnavailableModel],
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:query')],
)
async def get_equipment_unavailable_detail(
    request: Request,
    equipment_unavailable_id: Annotated[int, Path(description='设备不可用区间ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    equipment_unavailable = await EquipmentUnavailableService.get_equipment_unavailable_detail_services(query_db, equipment_unavailable_id)
    if not equipment_unavailable:
        return ResponseUtil.failure(msg='设备不可用区间不存在')
    return ResponseUtil.success(model_content=EquipmentUnavailableModel.model_validate(equipment_unavailable))


@equipment_unavailable_controller.post(
    '',
    summary='新增设备不可用区间接口',
    description='用于新增设备不可用区间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:add')],
)
@Log(title='设备不可用区间', business_type=BusinessType.INSERT)
async def add_equipment_unavailable(
    request: Request,
    add_equipment_unavailable: EquipmentUnavailableModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_equipment_unavailable.created_by = current_user.user.user_id
    await EquipmentUnavailableService.add_equipment_unavailable_services(query_db, add_equipment_unavailable)
    logger.info('新增设备不可用区间成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_unavailable_controller.put(
    '',
    summary='编辑设备不可用区间接口',
    description='用于编辑设备不可用区间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:edit')],
)
@Log(title='设备不可用区间', business_type=BusinessType.UPDATE)
async def edit_equipment_unavailable(
    request: Request,
    edit_equipment_unavailable: EquipmentUnavailableModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_equipment_unavailable.updated_by = current_user.user.user_id
    await EquipmentUnavailableService.edit_equipment_unavailable_services(query_db, edit_equipment_unavailable)
    logger.info('编辑设备不可用区间成功')
    return ResponseUtil.success(msg='修改成功')


@equipment_unavailable_controller.delete(
    '/{equipment_unavailable_ids}',
    summary='删除设备不可用区间接口',
    description='用于删除设备不可用区间',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:remove')],
)
@Log(title='设备不可用区间', business_type=BusinessType.DELETE)
async def delete_equipment_unavailable(
    request: Request,
    equipment_unavailable_ids: Annotated[str, Path(description='需要删除的设备不可用区间ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_equipment_unavailable = DeleteEquipmentUnavailableModel(ids=equipment_unavailable_ids)
    await EquipmentUnavailableService.delete_equipment_unavailable_services(query_db, delete_equipment_unavailable)
    logger.info('删除设备不可用区间成功')
    return ResponseUtil.success(msg='删除成功')


@equipment_unavailable_controller.get(
    '/byEquipment/{equipment_id}',
    summary='根据设备ID获取不可用区间列表',
    description='用于获取指定设备的所有不可用区间',
    response_model=DataResponseModel[list[EquipmentUnavailableModel]],
    dependencies=[UserInterfaceAuthDependency('system:equipmentUnavailable:query')],
)
async def get_unavailable_by_equipment(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    items = await EquipmentUnavailableService.get_unavailable_by_equipment_id_services(query_db, equipment_id)
    return ResponseUtil.success(data=[EquipmentUnavailableModel.model_validate(item).model_dump(by_alias=True) for item in items])
