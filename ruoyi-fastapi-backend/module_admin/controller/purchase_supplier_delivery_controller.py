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
    PurchaseSupplierDeliveryExceptionActionModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
    PurchaseSupplierDeliveryQrResolveModel,
    PurchaseSupplierDeliveryModifyRequestModel,
    PurchaseSupplierDeliveryModifySubmitModel,
    PurchaseSupplierDeliveryPageQueryModel,
    PurchaseSupplierDeliveryProcessModel,
    PurchaseSupplierDeliveryUpdateModel,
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
    '/modifiable-list',
    summary='Get modifiable supplier delivery list',
    response_model=PageResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:modifyDelivery')],
)
async def get_purchase_supplier_delivery_modifiable_list(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    query.only_modifiable = True
    query.exclude_pending_modify = True
    result = await PurchaseSupplierDeliveryService.get_delivery_list_services(query_db, query, is_page=True)
    logger.info('Get modifiable supplier delivery list successfully')
    return ResponseUtil.success(model_content=result)


@purchase_supplier_delivery_controller.get(
    '/{delivery_id}/modify-preview',
    summary='Get supplier delivery modify preview',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:query')],
)
async def get_purchase_supplier_delivery_modify_preview(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_delivery_modify_preview_services(query_db, delivery_id)
    logger.info('Get supplier delivery modify preview successfully')
    return ResponseUtil.success(data=result)


@purchase_supplier_delivery_controller.post(
    '/{delivery_id}/modify-request',
    summary='Create supplier delivery modify request',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryModifyRequestModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:modifyDelivery')],
)
@Log(title='Supplier Delivery Modify Request', business_type=BusinessType.INSERT)
async def create_purchase_supplier_delivery_modify_request(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    payload: PurchaseSupplierDeliveryModifySubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.create_delivery_modify_request_services(
        query_db,
        delivery_id,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Create supplier delivery modify request successfully')
    return ResponseUtil.success(data=result, msg='已提交发货单修改申请，等待供应商确认')


@purchase_supplier_delivery_controller.get(
    '/scan',
    summary='Resolve supplier delivery QR code',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryQrResolveModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:query')],
)
async def resolve_purchase_supplier_delivery_qr(
    request: Request,
    token: Annotated[str, Query(description='Delivery QR token')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    version: Annotated[int | None, Query(description='Delivery QR version')] = None,
) -> Response:
    result = await PurchaseSupplierDeliveryService.resolve_delivery_qr_services(query_db, token, version)
    if result.delivery is not None:
        detail = await PurchaseSupplierDeliveryService.get_delivery_detail_services(query_db, int(result.delivery.id))
        result.delivery = PurchaseSupplierDeliveryModel.model_validate(detail, from_attributes=True) if detail else result.delivery
    logger.info('Resolve purchase supplier delivery QR successfully')
    return ResponseUtil.success(data=result)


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


@purchase_supplier_delivery_controller.get(
    '/exception/list',
    summary='Get supplier delivery exception list',
    response_model=PageResponseModel[PurchaseSupplierDeliveryExceptionModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:list')],
)
async def get_purchase_supplier_delivery_exception_list(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryExceptionPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_delivery_exception_list_services(query_db, query, is_page=True)
    logger.info('Get purchase supplier delivery exception list successfully')
    return ResponseUtil.success(model_content=result)


@purchase_supplier_delivery_controller.put(
    '/exception/{exception_id}/action',
    summary='Update supplier delivery exception status',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDeliveryException:handle')],
)
@Log(title='Supplier Delivery Exception', business_type=BusinessType.UPDATE)
async def action_purchase_supplier_delivery_exception(
    request: Request,
    exception_id: Annotated[int, Path(description='Exception ID')],
    payload: PurchaseSupplierDeliveryExceptionActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.action_delivery_exception_services(
        query_db,
        exception_id,
        payload,
        current_user.user.user_id,
    )
    logger.info('Action purchase supplier delivery exception successfully')
    return ResponseUtil.success(msg='处理成功')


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
    return ResponseUtil.success(msg='发货单直入库入口已停用，请先完成到货确认后再进入入库页面')


@purchase_supplier_delivery_controller.post(
    '/{delivery_id}/process',
    summary='Process supplier delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:inbound')],
)
@Log(title='Supplier Delivery Process', business_type=BusinessType.INSERT)
async def process_purchase_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    payload: PurchaseSupplierDeliveryProcessModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.process_delivery_services(
        query_db,
        delivery_id,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Process purchase supplier delivery successfully')
    return ResponseUtil.success(msg='发货处理入口已停用，请前往到货确认页面处理', dict_content=result)


@purchase_supplier_delivery_controller.put(
    '/{delivery_id}',
    summary='Update supplier delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:edit')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.UPDATE)
async def update_purchase_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    payload: PurchaseSupplierDeliveryUpdateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.update_delivery_services(
        query_db,
        delivery_id,
        payload,
        None,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Update purchase supplier delivery successfully')
    return ResponseUtil.success(msg='淇敼鎴愬姛')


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
