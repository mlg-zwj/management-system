from typing import Annotated

from fastapi import Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from common.router import APIRouterPro
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.annotation.log_annotation import Log
from common.enums import BusinessType
from module_admin.entity.vo.delivery_change_vo import (
    DeliveryChangeModel,
    DeliveryChangePageQueryModel,
    DeleteDeliveryChangeModel,
    ApproveDeliveryChangeModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.delivery_change_service import DeliveryChangeService
from utils.response_util import ResponseUtil
from utils.log_util import logger

delivery_change_controller = APIRouterPro(
    prefix='/system/deliveryChange',
    order_num=16,
    tags=['业务管理-变更管理'],
    dependencies=[PreAuthDependency()],
)


@delivery_change_controller.get(
    '/list',
    response_model=PageResponseModel[DeliveryChangeModel],
    summary='获取变更管理列表',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:list')],
)
async def list_delivery_change(
    query: DeliveryChangePageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    result = await DeliveryChangeService.get_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@delivery_change_controller.get(
    '/{id}',
    response_model=DynamicResponseModel[DeliveryChangeModel],
    summary='获取变更详情',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:query')],
)
async def get_delivery_change(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await DeliveryChangeService.get_detail_services(db, id)
    model = DeliveryChangeModel.model_validate(result) if result else None
    return ResponseUtil.success(model_content=model)


@delivery_change_controller.post(
    '',
    response_model=ResponseBaseModel,
    summary='新增变更',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:add')],
)
@Log(title='变更管理', business_type=BusinessType.INSERT)
async def add_delivery_change(
    request: Request,
    model: DeliveryChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
):
    await DeliveryChangeService.add_services(query_db, model, current_user.user.user_id)
    logger.info('新增变更成功')
    return ResponseUtil.success(msg='新增成功')


@delivery_change_controller.put(
    '',
    response_model=ResponseBaseModel,
    summary='修改变更',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:edit')],
)
@Log(title='变更管理', business_type=BusinessType.UPDATE)
async def update_delivery_change(
    request: Request,
    model: DeliveryChangeModel,
    db: AsyncSession = Depends(get_db),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await DeliveryChangeService.edit_services(db, model)
    logger.info('修改变更成功')
    return ResponseUtil.success(msg='修改成功')


@delivery_change_controller.delete(
    '/{ids}',
    response_model=ResponseBaseModel,
    summary='删除变更',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:remove')],
)
@Log(title='变更管理', business_type=BusinessType.DELETE)
async def delete_delivery_change(
    request: Request,
    ids: str,
    db: AsyncSession = Depends(get_db),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
):
    await DeliveryChangeService.delete_services(db, DeleteDeliveryChangeModel(ids=ids))
    logger.info('删除变更成功')
    return ResponseUtil.success(msg='删除成功')


@delivery_change_controller.put(
    '/approve',
    response_model=ResponseBaseModel,
    summary='审批变更',
    dependencies=[UserInterfaceAuthDependency('system:deliveryChange:approve')],
)
@Log(title='变更管理', business_type=BusinessType.UPDATE)
async def approve_delivery_change(
    request: Request,
    approve_model: ApproveDeliveryChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
):
    await DeliveryChangeService.approve_services(query_db, approve_model, current_user.user.user_id)
    logger.info('审批变更成功')
    return ResponseUtil.success(msg='审批成功')
