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
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_direct_delivery_vo import (
    DeletePurchaseDirectDeliveryModel,
    PurchaseDirectDeliveryConfirmModel,
    PurchaseDirectDeliveryModel,
    PurchaseDirectDeliveryPageQueryModel,
    PurchaseDirectDeliveryShipModel,
    PurchaseDirectDeliveryVirtualOutboundModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_direct_delivery_service import PurchaseDirectDeliveryService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_direct_delivery_controller = APIRouterPro(
    prefix='/purchase/direct-delivery',
    order_num=22,
    tags=['Purchase Management - Direct Delivery'],
    dependencies=[PreAuthDependency()],
)


@purchase_direct_delivery_controller.get(
    '/list',
    summary='Get purchase direct delivery list',
    response_model=PageResponseModel[PurchaseDirectDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:list')],
)
async def get_purchase_direct_delivery_list(
    request: Request,
    query: Annotated[PurchaseDirectDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseDirectDeliveryService.get_purchase_direct_delivery_list_services(query_db, query, is_page=True)
    logger.info('Get purchase direct delivery list successfully')
    return ResponseUtil.success(model_content=result)


@purchase_direct_delivery_controller.post(
    '/batch',
    summary='Batch create purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:add')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.INSERT)
async def add_purchase_direct_delivery_batch(
    request: Request,
    add_direct_deliveries: list[PurchaseDirectDeliveryModel],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    now = datetime.now()
    for item in add_direct_deliveries:
        item.created_by = current_user.user.user_id
        item.created_at = now
    created_count = await PurchaseDirectDeliveryService.add_purchase_direct_delivery_batch_services(
        query_db, add_direct_deliveries
    )
    logger.info('Batch create purchase direct delivery successfully')
    return ResponseUtil.success(msg=f'新增成功，共 {created_count} 条')


@purchase_direct_delivery_controller.post(
    '',
    summary='Create purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:add')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.INSERT)
async def add_purchase_direct_delivery(
    request: Request,
    add_direct_delivery: PurchaseDirectDeliveryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_direct_delivery.created_by = current_user.user.user_id
    add_direct_delivery.created_at = datetime.now()
    await PurchaseDirectDeliveryService.add_purchase_direct_delivery_services(query_db, add_direct_delivery)
    logger.info('Create purchase direct delivery successfully')
    return ResponseUtil.success(msg='新增成功')


@purchase_direct_delivery_controller.put(
    '',
    summary='Update purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.UPDATE)
async def edit_purchase_direct_delivery(
    request: Request,
    edit_direct_delivery: PurchaseDirectDeliveryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_direct_delivery.updated_at = datetime.now()
    edit_direct_delivery.updated_by = current_user.user.user_id
    await PurchaseDirectDeliveryService.edit_purchase_direct_delivery_services(query_db, edit_direct_delivery)
    logger.info('Update purchase direct delivery successfully')
    return ResponseUtil.success(msg='修改成功')


@purchase_direct_delivery_controller.delete(
    '/{direct_delivery_ids}',
    summary='Delete purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:remove')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.DELETE)
async def delete_purchase_direct_delivery(
    request: Request,
    direct_delivery_ids: Annotated[str, Path(description='Direct delivery IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_direct_delivery = DeletePurchaseDirectDeliveryModel(ids=direct_delivery_ids)
    await PurchaseDirectDeliveryService.delete_purchase_direct_delivery_services(query_db, delete_direct_delivery)
    logger.info('Delete purchase direct delivery successfully')
    return ResponseUtil.success(msg='删除成功')


@purchase_direct_delivery_controller.get(
    '/{direct_delivery_id}',
    summary='Get purchase direct delivery detail',
    response_model=DynamicResponseModel[PurchaseDirectDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:query')],
)
async def query_detail_purchase_direct_delivery(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseDirectDeliveryService.get_purchase_direct_delivery_detail_services(query_db, direct_delivery_id)
    model = PurchaseDirectDeliveryModel.model_validate(result, from_attributes=True) if result else None
    logger.info('Get purchase direct delivery detail successfully')
    return ResponseUtil.success(data=model)


@purchase_direct_delivery_controller.put(
    '/{direct_delivery_id}/supplier-ship',
    summary='Supplier shipment for purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.UPDATE)
async def supplier_ship_purchase_direct_delivery(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    ship_info: PurchaseDirectDeliveryShipModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.supplier_ship_services(
        query_db, direct_delivery_id, ship_info, current_user.user.user_id
    )
    logger.info('Supplier shipment updated successfully')
    return ResponseUtil.success(msg='发货成功')


@purchase_direct_delivery_controller.put(
    '/{direct_delivery_id}/processor-confirm',
    summary='Processor confirms purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.UPDATE)
async def processor_confirm_purchase_direct_delivery(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    confirm_info: PurchaseDirectDeliveryConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.processor_confirm_services(
        query_db,
        direct_delivery_id,
        confirm_info,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Processor confirmed purchase direct delivery successfully')
    return ResponseUtil.success(msg='委外确认成功')


@purchase_direct_delivery_controller.put(
    '/{direct_delivery_id}/company-confirm',
    summary='Company confirms purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.UPDATE)
async def company_confirm_purchase_direct_delivery(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    confirm_info: PurchaseDirectDeliveryConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.company_confirm_services(
        query_db,
        direct_delivery_id,
        confirm_info,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Company confirmed purchase direct delivery successfully')
    return ResponseUtil.success(msg='本公司确认成功')


@purchase_direct_delivery_controller.put(
    '/{direct_delivery_id}/cancel',
    summary='Cancel purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery', business_type=BusinessType.UPDATE)
async def cancel_purchase_direct_delivery(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.cancel_purchase_direct_delivery_services(
        query_db, direct_delivery_id, current_user.user.user_id
    )
    logger.info('Cancel purchase direct delivery successfully')
    return ResponseUtil.success(msg='取消成功')


@purchase_direct_delivery_controller.post(
    '/{direct_delivery_id}/virtual-inbound',
    summary='Create virtual inbound for purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery Virtual Inbound', business_type=BusinessType.INSERT)
async def create_purchase_direct_delivery_virtual_inbound(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.create_virtual_inbound_services(
        query_db,
        direct_delivery_id,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Create purchase direct delivery virtual inbound successfully')
    return ResponseUtil.success(msg='生成虚拟入库成功')


@purchase_direct_delivery_controller.post(
    '/{direct_delivery_id}/virtual-outbound',
    summary='Create virtual outbound for purchase direct delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:directDelivery:edit')],
)
@Log(title='Purchase Direct Delivery Virtual Outbound', business_type=BusinessType.INSERT)
async def create_purchase_direct_delivery_virtual_outbound(
    request: Request,
    direct_delivery_id: Annotated[int, Path(description='Direct delivery ID')],
    payload: PurchaseDirectDeliveryVirtualOutboundModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDirectDeliveryService.create_virtual_outbound_services(
        query_db,
        direct_delivery_id,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Create purchase direct delivery virtual outbound successfully')
    return ResponseUtil.success(msg='生成虚拟出库成功')
