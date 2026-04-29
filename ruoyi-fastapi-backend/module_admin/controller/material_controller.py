from typing import Annotated

from fastapi import Body, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from common.router import APIRouterPro
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.annotation.log_annotation import Log
from common.enums import BusinessType
from module_admin.entity.vo.material_cleanup_vo import MaterialCleanupExecuteModel, MaterialCleanupQueryModel
from module_admin.entity.vo.material_vo import DeleteMaterialModel, MaterialModel, MaterialPageQueryModel, MaterialStatusActionModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_cleanup_service import MaterialCleanupService
from module_admin.service.material_service import MaterialService
from utils.response_util import ResponseUtil
from utils.log_util import logger

material_controller = APIRouterPro(
    prefix='/system/material',
    order_num=17,
    tags=['主数据-物料管理'],
    dependencies=[PreAuthDependency()],
)


@material_controller.get(
    '/list',
    response_model=PageResponseModel[MaterialModel],
    summary='获取物料列表',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def list_material(
    query: MaterialPageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    result = await MaterialService.get_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@material_controller.get(
    '/{id}',
    response_model=DynamicResponseModel[MaterialModel],
    summary='获取物料详情',
    dependencies=[UserInterfaceAuthDependency('system:material:query')],
)
async def get_material(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await MaterialService.get_detail_services(db, id)
    model = MaterialModel.model_validate(result) if result else None
    return ResponseUtil.success(model_content=model)


@material_controller.post(
    '',
    response_model=ResponseBaseModel,
    summary='新增物料',
    dependencies=[UserInterfaceAuthDependency('system:material:add')],
)
@Log(title='物料管理', business_type=BusinessType.INSERT)
async def add_material(
    request: Request,
    model: MaterialModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
):
    model.created_by = current_user.user.user_id
    await MaterialService.add_services(query_db, model)
    logger.info('新增物料成功')
    return ResponseUtil.success(msg='新增成功')


@material_controller.put(
    '',
    response_model=ResponseBaseModel,
    summary='修改物料',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='物料管理', business_type=BusinessType.UPDATE)
async def update_material(
    request: Request,
    model: MaterialModel,
    db: AsyncSession = Depends(get_db),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await MaterialService.edit_services(db, model)
    logger.info('修改物料成功')
    return ResponseUtil.success(msg='修改成功')


@material_controller.delete(
    '/{ids}',
    response_model=ResponseBaseModel,
    summary='删除物料',
    dependencies=[UserInterfaceAuthDependency('system:material:remove')],
)
@Log(title='物料管理', business_type=BusinessType.DELETE)
async def delete_material(
    request: Request,
    ids: str,
    db: AsyncSession = Depends(get_db),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await MaterialService.delete_services(db, DeleteMaterialModel(ids=ids))
    logger.info('删除物料成功')
    return ResponseUtil.success(msg='删除成功')


@material_controller.post(
    '/{id}/disable',
    response_model=ResponseBaseModel,
    summary='停用物料',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='物料管理', business_type=BusinessType.UPDATE)
async def disable_material(
    request: Request,
    id: int,
    action: MaterialStatusActionModel = Body(default=MaterialStatusActionModel()),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await MaterialService.disable_services(query_db, id, action.reason, current_user.user.user_id if current_user else None)
    logger.info('停用物料成功')
    return ResponseUtil.success(msg='停用成功')


@material_controller.post(
    '/{id}/enable',
    response_model=ResponseBaseModel,
    summary='恢复物料',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='物料管理', business_type=BusinessType.UPDATE)
async def enable_material(
    request: Request,
    id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await MaterialService.enable_services(query_db, id, current_user.user.user_id if current_user else None)
    logger.info('恢复物料成功')
    return ResponseUtil.success(msg='恢复成功')


@material_controller.get(
    '/cleanup/orphans',
    response_model=ResponseBaseModel,
    summary='扫描孤儿物料',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def scan_orphan_materials(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    result = await MaterialCleanupService.scan_orphan_materials(query_db)
    return ResponseUtil.success(data=result)


@material_controller.get(
    '/cleanup/preview',
    response_model=ResponseBaseModel,
    summary='预览物料脏数据清理结果',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def preview_material_cleanup(
    query: MaterialCleanupQueryModel = Query(),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
):
    material_ids = [int(item) for item in query.ids.split(',')] if query.ids else []
    result = await MaterialCleanupService.build_cleanup_preview(query_db, material_ids)
    return ResponseUtil.success(data=result)


@material_controller.post(
    '/cleanup/hard-delete',
    response_model=ResponseBaseModel,
    summary='硬删除可清理的脏数据物料',
    dependencies=[UserInterfaceAuthDependency('system:material:remove')],
)
@Log(title='物料管理', business_type=BusinessType.CLEAN)
async def hard_delete_dirty_materials(
    request: Request,
    model: MaterialCleanupExecuteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    result = await MaterialCleanupService.hard_delete_dirty_materials(
        query_db,
        model.material_ids,
        current_user.user.user_id if current_user else None,
    )
    logger.info('脏数据物料硬删除成功')
    return ResponseUtil.success(data=result, msg='清理成功')
