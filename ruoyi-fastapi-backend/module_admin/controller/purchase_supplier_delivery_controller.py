from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    DeletePurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_supplier_delivery_controller = APIRouterPro(
    prefix='/purchase/supplier-delivery',
    order_num=23,
    tags=['Purchase Management - Supplier Delivery'],
    dependencies=[PreAuthDependency()],
)


@purchase_supplier_delivery_controller.get(
    '/list',
    summary='Get supplier delivery list',
    response_model=PageResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:list')],
)
async def get_purchase_supplier_delivery_list(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_delivery_list_services(query_db, query, is_page=True)
    logger.info('Get purchase supplier delivery list successfully')
    return ResponseUtil.success(model_content=result)


@purchase_supplier_delivery_controller.get(
    '/{delivery_id}',
    summary='Get supplier delivery detail',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:query')],
)
async def get_purchase_supplier_delivery_detail(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_delivery_detail_services(query_db, delivery_id)
    model = PurchaseSupplierDeliveryModel.model_validate(result, from_attributes=True) if result else None
    logger.info('Get purchase supplier delivery detail successfully')
    return ResponseUtil.success(data=model)


@purchase_supplier_delivery_controller.post(
    '/{delivery_id}/inbound',
    summary='Create inbound from supplier delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:inbound')],
)
@Log(title='Supplier Delivery Inbound', business_type=BusinessType.INSERT)
async def create_inbound_from_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.create_inbound_from_delivery_services(
        query_db,
        delivery_id,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Create inbound from supplier delivery successfully')
    return ResponseUtil.success(msg='已生成入库单')


@purchase_supplier_delivery_controller.put(
    '/{delivery_id}/cancel',
    summary='Cancel supplier delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:edit')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.UPDATE)
async def cancel_purchase_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.cancel_delivery_services(
        query_db, delivery_id, None, current_user.user.user_id
    )
    logger.info('Cancel purchase supplier delivery successfully')
    return ResponseUtil.success(msg='取消成功')


@purchase_supplier_delivery_controller.delete(
    '/{delivery_ids}',
    summary='Delete supplier delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:remove')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.DELETE)
async def delete_purchase_supplier_delivery(
    request: Request,
    delivery_ids: Annotated[str, Path(description='Delivery IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.delete_delivery_services(
        query_db, DeletePurchaseSupplierDeliveryModel(ids=delivery_ids)
    )
    logger.info('Delete purchase supplier delivery successfully')
    return ResponseUtil.success(msg='删除成功')
