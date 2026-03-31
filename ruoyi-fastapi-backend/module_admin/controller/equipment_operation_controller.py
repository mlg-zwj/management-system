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
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.vo.equipment_operation_vo import (
    EquipmentOperationModel,
    EquipmentOperationPageQueryModel,
    DeleteEquipmentOperationModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.equipment_operation_service import EquipmentOperationService
from utils.log_util import logger
from utils.response_util import ResponseUtil

equipment_operation_controller = APIRouterPro(
    prefix='/system/equipmentOperation', order_num=100, tags=['系统管理-设备工序关联'], dependencies=[PreAuthDependency()]
)


@equipment_operation_controller.get(
    '/list',
    summary='获取设备-工序关联列表接口',
    description='用于获取设备-工序关联列表',
    response_model=PageResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:list')],
)
async def get_equipment_operation_list(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    equipment_id: Annotated[int | None, Query(description='设备ID')] = None,
    operation_id: Annotated[int | None, Query(description='工序ID')] = None,
    page_num: Annotated[int, Query(description='当前页码')] = 1,
    page_size: Annotated[int, Query(description='每页记录数')] = 10
) -> Response:
    query_object = EquipmentOperationPageQueryModel(
        equipment_id=equipment_id,
        operation_id=operation_id,
        page_num=page_num,
        page_size=page_size
    )
    result = await EquipmentOperationService.get_equipment_operation_list_services(query_db, query_object, is_page=True)
    return ResponseUtil.success(result)


@equipment_operation_controller.get(
    '/{equipment_operation_id}',
    summary='获取设备-工序关联详情接口',
    description='用于获取设备-工序关联详情',
    response_model=DataResponseModel[EquipmentOperationModel],
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:query')],
)
async def get_equipment_operation_detail(
    request: Request,
    equipment_operation_id: Annotated[int, Path(description='设备-工序关联ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    equipment_operation = await EquipmentOperationService.get_equipment_operation_detail_services(query_db, equipment_operation_id)
    if not equipment_operation:
        return ResponseUtil.failure(msg='设备-工序关联不存在')
    return ResponseUtil.success(model_content=EquipmentOperationModel.model_validate(equipment_operation))


@equipment_operation_controller.post(
    '',
    summary='新增设备-工序关联接口',
    description='用于新增设备-工序关联',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:add')],
)
@Log(title='设备-工序关联', business_type=BusinessType.INSERT)
async def add_equipment_operation(
    request: Request,
    add_equipment_operation: EquipmentOperationModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_equipment_operation.created_by = current_user.user.user_id
    await EquipmentOperationService.add_equipment_operation_services(query_db, add_equipment_operation)
    logger.info('新增设备-工序关联成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_operation_controller.post(
    '/batch',
    summary='批量新增设备-工序关联接口',
    description='用于批量新增设备-工序关联',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:add')],
)
@Log(title='设备-工序关联', business_type=BusinessType.INSERT)
async def batch_add_equipment_operation(
    request: Request,
    items: list[EquipmentOperationModel],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    for item in items:
        item.created_by = current_user.user.user_id
    await EquipmentOperationService.batch_add_equipment_operation_services(query_db, items)
    logger.info('批量新增设备-工序关联成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_operation_controller.put(
    '',
    summary='编辑设备-工序关联接口',
    description='用于编辑设备-工序关联',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:edit')],
)
@Log(title='设备-工序关联', business_type=BusinessType.UPDATE)
async def edit_equipment_operation(
    request: Request,
    edit_equipment_operation: EquipmentOperationModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_equipment_operation.updated_by = current_user.user.user_id
    await EquipmentOperationService.edit_equipment_operation_services(query_db, edit_equipment_operation)
    logger.info('编辑设备-工序关联成功')
    return ResponseUtil.success(msg='修改成功')


@equipment_operation_controller.delete(
    '/{equipment_operation_ids}',
    summary='删除设备-工序关联接口',
    description='用于删除设备-工序关联',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:remove')],
)
@Log(title='设备-工序关联', business_type=BusinessType.DELETE)
async def delete_equipment_operation(
    request: Request,
    equipment_operation_ids: Annotated[str, Path(description='需要删除的设备-工序关联ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    delete_equipment_operation = DeleteEquipmentOperationModel(ids=equipment_operation_ids)
    await EquipmentOperationService.delete_equipment_operation_services(query_db, delete_equipment_operation)
    logger.info('删除设备-工序关联成功')
    return ResponseUtil.success(msg='删除成功')


@equipment_operation_controller.get(
    '/byEquipment/{equipment_id}',
    summary='根据设备ID获取支持的工序列表',
    description='用于获取指定设备支持的所有工序',
    response_model=DataResponseModel[list[EquipmentOperationModel]],
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:list')],
)
async def get_operations_by_equipment(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    items = await EquipmentOperationService.get_operations_by_equipment_id_services(query_db, equipment_id)
    return ResponseUtil.success(data=[EquipmentOperationModel.model_validate(item).model_dump(by_alias=True) for item in items])


@equipment_operation_controller.get(
    '/byOperation/{operation_id}',
    summary='根据工序ID获取支持的设备列表',
    description='用于获取支持指定工序的所有设备',
    response_model=DataResponseModel[list[EquipmentOperationModel]],
    dependencies=[UserInterfaceAuthDependency('system:equipmentOperation:list')],
)
async def get_equipment_by_operation(
    request: Request,
    operation_id: Annotated[int, Path(description='工序ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    items = await EquipmentOperationService.get_equipment_by_operation_id_services(query_db, operation_id)
    return ResponseUtil.success(data=[EquipmentOperationModel.model_validate(item).model_dump(by_alias=True) for item in items])
