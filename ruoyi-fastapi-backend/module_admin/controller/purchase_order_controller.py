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
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import (
    DeletePurchaseOrderModel,
    PurchaseOrderBatchCreateResultModel,
    PurchaseOrderModel,
    PurchaseOrderPageQueryModel,
    PurchaseOrderSplitPreviewResultModel,
    PurchaseOrderSplitRequestModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_order_controller = APIRouterPro(
    prefix='/purchase/order',
    order_num=21,
    tags=['Purchase Management - Purchase Order'],
    dependencies=[PreAuthDependency()],
)


@purchase_order_controller.get(
    '/list',
    summary='Get purchase order list',
    description='Get paginated purchase order list',
    response_model=PageResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def get_purchase_order_list(
    request: Request,
    purchase_order_page_query: Annotated[PurchaseOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_order_page_query_result = await PurchaseOrderService.get_purchase_order_list_services(
        query_db, purchase_order_page_query, is_page=True
    )
    logger.info('Get purchase order list successfully')
    return ResponseUtil.success(model_content=purchase_order_page_query_result)


@purchase_order_controller.post(
    '',
    summary='Create purchase order',
    description='Create a new purchase order',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
@Log(title='Purchase Order', business_type=BusinessType.INSERT)
async def add_purchase_order(
    request: Request,
    add_purchase_order: PurchaseOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_purchase_order.created_by = current_user.user.user_id
    add_purchase_order.created_at = datetime.now()
    add_purchase_order.buyer_id = add_purchase_order.buyer_id or current_user.user.user_id
    add_purchase_order.buyer_name = add_purchase_order.buyer_name or current_user.user.nick_name
    await PurchaseOrderService.add_purchase_order_services(query_db, add_purchase_order)
    logger.info('Create purchase order successfully')
    return ResponseUtil.success(msg='新增成功')


@purchase_order_controller.put(
    '',
    summary='Update purchase order',
    description='Update an existing purchase order',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:edit')],
)
@Log(title='Purchase Order', business_type=BusinessType.UPDATE)
async def edit_purchase_order(
    request: Request,
    edit_purchase_order: PurchaseOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_purchase_order.updated_at = datetime.now()
    edit_purchase_order.updated_by = current_user.user.user_id
    edit_purchase_order.buyer_id = edit_purchase_order.buyer_id or current_user.user.user_id
    edit_purchase_order.buyer_name = edit_purchase_order.buyer_name or current_user.user.nick_name
    await PurchaseOrderService.edit_purchase_order_services(query_db, edit_purchase_order)
    logger.info('Update purchase order successfully')
    return ResponseUtil.success(msg='修改成功')


@purchase_order_controller.delete(
    '/{purchase_order_ids}',
    summary='Delete purchase order',
    description='Delete purchase order by ids',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:remove')],
)
@Log(title='Purchase Order', business_type=BusinessType.DELETE)
async def delete_purchase_order(
    request: Request,
    purchase_order_ids: Annotated[str, Path(description='Purchase order IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_purchase_order = DeletePurchaseOrderModel(ids=purchase_order_ids)
    await PurchaseOrderService.delete_purchase_order_services(query_db, delete_purchase_order)
    logger.info('Delete purchase order successfully')
    return ResponseUtil.success(msg='删除成功')


@purchase_order_controller.post(
    '/split/preview',
    summary='Preview grouped purchase orders from purchase requests',
    description='Preview split result by (supplier_id, mold_id)',
    response_model=DataResponseModel[PurchaseOrderSplitPreviewResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
async def preview_split_purchase_orders(
    request: Request,
    split_request: PurchaseOrderSplitRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    preview_result = await PurchaseOrderService.preview_split_purchase_orders_services(query_db, split_request)
    logger.info('Preview purchase order split successfully')
    return ResponseUtil.success(data=preview_result)


@purchase_order_controller.post(
    '/split/create',
    summary='Create grouped purchase orders from purchase requests',
    description='Batch create purchase orders by (supplier_id, mold_id)',
    response_model=DataResponseModel[PurchaseOrderBatchCreateResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
@Log(title='Purchase Order', business_type=BusinessType.INSERT)
async def create_split_purchase_orders(
    request: Request,
    split_request: PurchaseOrderSplitRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    create_result = await PurchaseOrderService.create_purchase_orders_from_split_services(
        query_db,
        split_request,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Create split purchase orders successfully')
    return ResponseUtil.success(msg='批量生成成功', data=create_result)


@purchase_order_controller.get(
    '/detail/list/{order_id}',
    summary='Get purchase order detail list',
    description='Get purchase order details by order id',
    response_model=DataResponseModel[list[PurchaseOrderDetailModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def get_purchase_order_detail_list(
    request: Request,
    order_id: Annotated[int, Path(description='Purchase order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(query_db, order_id)
    logger.info('Get purchase order detail list successfully')
    return ResponseUtil.success(data=detail_list)


@purchase_order_controller.get(
    '/{purchase_order_id}',
    summary='Get purchase order detail',
    description='Get purchase order detail by id',
    response_model=DynamicResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:query')],
)
async def query_detail_purchase_order(
    request: Request,
    purchase_order_id: Annotated[int, Path(description='Purchase order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_order = await PurchaseOrderService.get_purchase_order_detail_services(query_db, purchase_order_id)
    logger.info('Get purchase order detail successfully')
    purchase_order_model = PurchaseOrderModel.model_validate(purchase_order) if purchase_order else None
    return ResponseUtil.success(data=purchase_order_model)


@purchase_order_controller.put(
    '/{purchase_order_id}/confirm',
    summary='Confirm purchase order',
    description='Confirm a purchase order in pending status',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:edit')],
)
@Log(title='Purchase Order', business_type=BusinessType.UPDATE)
async def confirm_purchase_order(
    request: Request,
    purchase_order_id: Annotated[int, Path(description='Purchase order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseOrderService.confirm_purchase_order_services(query_db, purchase_order_id, current_user.user.user_id)
    logger.info('Confirmed purchase order successfully')
    return ResponseUtil.success(msg='确认成功')
