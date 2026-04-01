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
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel, DataResponseModel
from module_admin.entity.vo.purchase_order_vo import (
    PurchaseOrderModel,
    PurchaseOrderPageQueryModel,
    DeletePurchaseOrderModel,
)
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_order_controller = APIRouterPro(
    prefix='/purchase/order', order_num=21, tags=['采购管理-采购订单'], dependencies=[PreAuthDependency()]
)


@purchase_order_controller.get(
    '/list',
    summary='获取采购订单分页列表接口',
    description='用于获取采购订单分页列表',
    response_model=PageResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def get_purchase_order_list(
    request: Request,
    purchase_order_page_query: Annotated[PurchaseOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_order_page_query_result = await PurchaseOrderService.get_purchase_order_list_services(
        query_db, purchase_order_page_query, is_page=True
    )
    logger.info('获取采购订单列表成功')
    return ResponseUtil.success(model_content=purchase_order_page_query_result)


@purchase_order_controller.post(
    '',
    summary='新增采购订单接口',
    description='用于新增采购订单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
@Log(title='采购订单', business_type=BusinessType.INSERT)
async def add_purchase_order(
    request: Request,
    add_purchase_order: PurchaseOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_purchase_order.created_by = current_user.user.user_id
    add_purchase_order.created_at = datetime.now()
    add_purchase_order.buyer_id = add_purchase_order.buyer_id or current_user.user.user_id
    add_purchase_order.buyer_name = add_purchase_order.buyer_name or current_user.user.nick_name
    await PurchaseOrderService.add_purchase_order_services(query_db, add_purchase_order)
    logger.info('新增采购订单成功')
    return ResponseUtil.success(msg='新增成功')


@purchase_order_controller.put(
    '',
    summary='编辑采购订单接口',
    description='用于编辑采购订单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:edit')],
)
@Log(title='采购订单', business_type=BusinessType.UPDATE)
async def edit_purchase_order(
    request: Request,
    edit_purchase_order: PurchaseOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_purchase_order.updated_at = datetime.now()
    edit_purchase_order.updated_by = current_user.user.user_id
    edit_purchase_order.buyer_id = edit_purchase_order.buyer_id or current_user.user.user_id
    edit_purchase_order.buyer_name = edit_purchase_order.buyer_name or current_user.user.nick_name
    await PurchaseOrderService.edit_purchase_order_services(query_db, edit_purchase_order)
    logger.info('编辑采购订单成功')
    return ResponseUtil.success(msg='修改成功')


@purchase_order_controller.delete(
    '/{purchase_order_ids}',
    summary='删除采购订单接口',
    description='用于删除采购订单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:remove')],
)
@Log(title='采购订单', business_type=BusinessType.DELETE)
async def delete_purchase_order(
    request: Request,
    purchase_order_ids: Annotated[str, Path(description='需要删除的采购订单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_purchase_order = DeletePurchaseOrderModel(ids=purchase_order_ids)
    await PurchaseOrderService.delete_purchase_order_services(query_db, delete_purchase_order)
    logger.info('删除采购订单成功')
    return ResponseUtil.success(msg='删除成功')


@purchase_order_controller.get(
    '/detail/list/{order_id}',
    summary='根据订单ID获取采购订单明细接口',
    description='用于根据订单ID获取采购订单明细列表',
    response_model=DataResponseModel[list[PurchaseOrderDetailModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def get_purchase_order_detail_list(
    request: Request,
    order_id: Annotated[int, Path(description='采购订单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(query_db, order_id)
    logger.info('获取采购订单明细列表成功')
    return ResponseUtil.success(data=detail_list)


@purchase_order_controller.get(
    '/{purchase_order_id}',
    summary='获取采购订单详情接口',
    description='用于获取指定采购订单的详情信息',
    response_model=DynamicResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:query')],
)
async def query_detail_purchase_order(
    request: Request,
    purchase_order_id: Annotated[int, Path(description='采购订单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_order = await PurchaseOrderService.get_purchase_order_detail_services(query_db, purchase_order_id)
    logger.info('获取采购订单详情成功')
    purchase_order_model = PurchaseOrderModel.model_validate(purchase_order) if purchase_order else None
    return ResponseUtil.success(data=purchase_order_model)
