from datetime import datetime
from typing import Annotated
from fastapi import File, Path, Query, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.equipment_operation_vo import EquipmentOperationModel
from module_admin.entity.vo.equipment_vo import (
    DeleteEquipmentModel,
    EquipmentExportModel,
    EquipmentModel,
    EquipmentPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.equipment_service import EquipmentService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

equipment_controller = APIRouterPro(
    prefix='/system/equipment', order_num=10, tags=['设备管理-主资源管理'], dependencies=[PreAuthDependency()]
)


@equipment_controller.get(
    '/list',
    summary='获取主资源分页列表接口',
    description='用于获取主资源分页列表',
    response_model=PageResponseModel[EquipmentModel],
    dependencies=[UserInterfaceAuthDependency('system:equipment:list')],
)
async def list_equipment(
    request: Request,
    query: Annotated[EquipmentPageQueryModel, Query()],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await EquipmentService.get_equipment_list_services(db, query, is_page=True)
    logger.info('获取主资源列表成功')
    return ResponseUtil.success(model_content=result)


@equipment_controller.get(
    '/{equipment_id}',
    summary='获取主资源详情接口',
    description='用于获取指定主资源的详情信息',
    response_model=DynamicResponseModel[EquipmentModel],
    dependencies=[UserInterfaceAuthDependency('system:equipment:query')],
)
async def get_equipment(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_result = await EquipmentService.get_equipment_detail_services(db, equipment_id)
    logger.info(f'获取equipment_id为{equipment_id}的信息成功')
    equipment_model = EquipmentModel.model_validate(detail_result) if detail_result else None
    return ResponseUtil.success(model_content=equipment_model)


@equipment_controller.post(
    '',
    summary='新增主资源接口',
    description='用于新增主资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipment:add')],
)
@Log(title='主资源管理', business_type=BusinessType.INSERT)
async def add_equipment(
    request: Request,
    add_model: EquipmentModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_model.created_by = current_user.user.user_id
    add_model.created_at = datetime.now()
    await EquipmentService.add_equipment_services(db, add_model)
    logger.info('新增主资源成功')
    return ResponseUtil.success(msg='新增成功')


@equipment_controller.put(
    '',
    summary='编辑主资源接口',
    description='用于编辑主资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipment:edit')],
)
@Log(title='主资源管理', business_type=BusinessType.UPDATE)
async def update_equipment(
    request: Request,
    edit_model: EquipmentModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_model.updated_at = datetime.now()
    edit_model.updated_by = current_user.user.user_id
    await EquipmentService.edit_equipment_services(db, edit_model)
    logger.info('编辑主资源成功')
    return ResponseUtil.success(msg='修改成功')


@equipment_controller.delete(
    '/{equipment_ids}',
    summary='删除主资源接口',
    description='用于删除主资源',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipment:remove')],
)
@Log(title='主资源管理', business_type=BusinessType.DELETE)
async def delete_equipment(
    request: Request,
    equipment_ids: Annotated[str, Path(description='需要删除的设备ID')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_model = DeleteEquipmentModel(ids=equipment_ids)
    await EquipmentService.delete_equipment_services(db, delete_model)
    logger.info('删除主资源成功')
    return ResponseUtil.success(msg='删除成功')


@equipment_controller.get(
    '/{equipment_id}/operations',
    summary='获取设备关联的工序列表接口',
    description='用于获取设备关联的工序列表',
    response_model=DataResponseModel[list[EquipmentOperationModel]],
    dependencies=[UserInterfaceAuthDependency('system:equipment:query')],
)
async def get_equipment_operations(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await EquipmentService.get_equipment_operations_services(db, equipment_id)
    logger.info(f'获取设备{equipment_id}的工序列表成功')
    return ResponseUtil.success(data=[EquipmentOperationModel.model_validate(item).model_dump(by_alias=True) for item in result])


@equipment_controller.put(
    '/{equipment_id}/operations',
    summary='更新设备关联的工序列表接口',
    description='用于更新设备关联的工序列表',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipment:edit')],
)
@Log(title='主资源管理', business_type=BusinessType.UPDATE)
async def update_equipment_operations(
    request: Request,
    equipment_id: Annotated[int, Path(description='设备ID')],
    operations: list[EquipmentOperationModel],
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    for op in operations:
        op.equipment_id = equipment_id
        op.created_by = current_user.user.user_id
        if op.is_supported is None:
            op.is_supported = 1
    await EquipmentService.update_equipment_operations_services(db, equipment_id, operations)
    logger.info(f'更新设备{equipment_id}的工序列表成功')
    return ResponseUtil.success(msg='保存成功')


@equipment_controller.post(
    '/import',
    summary='导入主资源Excel接口',
    description='用于导入主资源Excel数据',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:equipment:add')],
)
@Log(title='主资源管理', business_type=BusinessType.IMPORT)
async def import_equipment_excel(
    request: Request,
    file: UploadFile = File(..., description='Excel文件'),
    db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await EquipmentService.import_equipment_excel_services(
            db, file, current_user.user.user_id
        )
        logger.info(f'用户 {current_user.user.user_name} 导入主资源Excel成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await db.rollback()
        logger.error(f'导入主资源Excel失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')


@equipment_controller.post(
    '/export',
    summary='导出主资源列表接口',
    description='用于导出符合条件的主资源数据',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:equipment:list')],
)
@Log(title='主资源管理', business_type=BusinessType.EXPORT)
async def export_equipment_list(
    request: Request,
    query: Annotated[EquipmentExportModel, Query()],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    query_result = await EquipmentService.get_equipment_export_data_services(db, query)
    export_result = await EquipmentService.export_equipment_list_services(query_result)
    logger.info('导出主资源成功')
    return ResponseUtil.streaming(data=bytes2file_response(export_result))
