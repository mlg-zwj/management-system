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
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel, MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel, PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
    PurchaseSupplierDeliveryModifyActionModel,
    PurchaseSupplierDeliveryModifyRequestModel,
    PurchaseSupplierDeliveryPageQueryModel,
    PurchaseSupplierDeliveryUpdateModel,
    SupplierDeliveryAvailableDetailQueryModel,
    SupplierExceptionSubmitModel,
    SupplierMoldQueryModel,
    SupplierOrderConfirmModel,
    SupplierOrderProgressModel,
    SupplierQuoteSubmitModel,
    SupplierQuoteTaskQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from module_admin.service.purchase_supplier_quote_service import PurchaseSupplierQuoteService
from utils.log_util import logger
from utils.response_util import ResponseUtil

supplier_portal_controller = APIRouterPro(
    prefix='/supplier',
    order_num=30,
    tags=['Supplier Portal'],
    dependencies=[PreAuthDependency()],
)


def _current_partner_id(current_user: CurrentUserModel) -> int:
    return PurchaseSupplierDeliveryService.require_supplier_partner_id(getattr(current_user.user, 'partner_id', None))


@supplier_portal_controller.get(
    '/query/by-mold',
    summary='Supplier query own orders and deliveries by mold no',
    response_model=DynamicResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:list')],
)
async def get_supplier_query_by_mold(
    request: Request,
    query: Annotated[SupplierMoldQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_mold_query_services(
        query_db,
        query,
        _current_partner_id(current_user),
    )
    logger.info('Get supplier mold query successfully')
    return ResponseUtil.success(data=result)


@supplier_portal_controller.post(
    '/exception',
    summary='Supplier submits order exception or delay request',
    response_model=DynamicResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:progress')],
)
@Log(title='Supplier Order Exception', business_type=BusinessType.INSERT)
async def submit_supplier_exception(
    request: Request,
    payload: SupplierExceptionSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.submit_supplier_exception_services(
        query_db,
        payload,
        _current_partner_id(current_user),
        current_user.user.user_id,
    )
    logger.info('Supplier submitted exception successfully')
    return ResponseUtil.success(data=result, msg='异常已提交')


@supplier_portal_controller.get(
    '/quote-task/list',
    summary='Supplier quote task list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('supplier:quote:list')],
)
async def get_supplier_quote_task_list(
    request: Request,
    query: Annotated[SupplierQuoteTaskQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierQuoteService.get_supplier_quote_task_list_services(
        query_db,
        query,
        _current_partner_id(current_user),
    )
    logger.info('Get supplier quote task list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_portal_controller.post(
    '/quote-task/{task_id}/submit',
    summary='Supplier submits quote',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:quote:submit')],
)
@Log(title='Supplier Quote Task', business_type=BusinessType.UPDATE)
async def submit_supplier_quote_task(
    request: Request,
    task_id: Annotated[int, Path(description='Quote task ID')],
    payload: SupplierQuoteSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierQuoteService.submit_supplier_quote_services(
        query_db,
        task_id,
        _current_partner_id(current_user),
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier submitted quote successfully')
    return ResponseUtil.success(data=result, msg='鎶ヤ环鎴愬姛')


@supplier_portal_controller.get(
    '/purchase-order/list',
    summary='Supplier purchase order list',
    response_model=PageResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:list')],
)
async def get_supplier_purchase_order_list(
    request: Request,
    query: Annotated[PurchaseOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_order_list_services(
        query_db, query, _current_partner_id(current_user), is_page=True
    )
    logger.info('Get supplier purchase order list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_portal_controller.get(
    '/purchase-order/{order_id}',
    summary='Supplier purchase order detail',
    response_model=DynamicResponseModel[PurchaseOrderModel],
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:query')],
)
async def get_supplier_purchase_order_detail(
    request: Request,
    order_id: Annotated[int, Path(description='Purchase order ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_order_detail_services(
        query_db, order_id, _current_partner_id(current_user)
    )
    logger.info('Get supplier purchase order detail successfully')
    return ResponseUtil.success(data=PurchaseOrderModel.model_validate(result))


@supplier_portal_controller.put(
    '/purchase-order/{order_id}/accept',
    summary='Supplier accepts purchase order',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:accept')],
)
@Log(title='Supplier Purchase Order', business_type=BusinessType.UPDATE)
async def accept_supplier_purchase_order(
    request: Request,
    order_id: Annotated[int, Path(description='Purchase order ID')],
    confirm_info: SupplierOrderConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.accept_supplier_order_services(
        query_db,
        order_id,
        _current_partner_id(current_user),
        confirm_info,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier accepted purchase order successfully')
    return ResponseUtil.success(msg='鎺ュ崟鎴愬姛')


@supplier_portal_controller.put(
    '/purchase-order/{order_id}/reject',
    summary='Supplier rejects purchase order',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:accept')],
)
@Log(title='Supplier Purchase Order', business_type=BusinessType.UPDATE)
async def reject_supplier_purchase_order(
    request: Request,
    order_id: Annotated[int, Path(description='Purchase order ID')],
    confirm_info: SupplierOrderConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.reject_supplier_order_services(
        query_db,
        order_id,
        _current_partner_id(current_user),
        confirm_info,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier rejected purchase order successfully')
    return ResponseUtil.success(msg='鎷掔粷鎴愬姛')


@supplier_portal_controller.put(
    '/purchase-order/detail/{detail_id}/progress',
    summary='Supplier updates purchase order detail progress',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:purchaseOrder:progress')],
)
@Log(title='Supplier Purchase Order Progress', business_type=BusinessType.UPDATE)
async def update_supplier_purchase_order_progress(
    request: Request,
    detail_id: Annotated[int, Path(description='Purchase order detail ID')],
    progress_info: SupplierOrderProgressModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.update_supplier_progress_services(
        query_db, detail_id, _current_partner_id(current_user), progress_info, current_user.user.user_id
    )
    logger.info('Supplier updated purchase order progress successfully')
    return ResponseUtil.success(msg='鏇存柊鎴愬姛')


@supplier_portal_controller.get(
    '/delivery/list',
    summary='Supplier delivery list',
    response_model=PageResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:list')],
)
async def get_supplier_delivery_list(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    query.partner_id = _current_partner_id(current_user)
    result = await PurchaseSupplierDeliveryService.get_delivery_list_services(query_db, query, is_page=True)
    logger.info('Get supplier delivery list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_portal_controller.get(
    '/delivery/available-destinations',
    summary='Supplier available delivery destinations',
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:add')],
)
async def get_supplier_delivery_available_destinations(
    request: Request,
    query: Annotated[SupplierDeliveryAvailableDetailQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_destination_services(
        query_db,
        _current_partner_id(current_user),
        query,
    )
    logger.info('Get supplier available delivery destinations successfully')
    return ResponseUtil.success(rows=rows)


@supplier_portal_controller.get(
    '/delivery/available-details',
    summary='Supplier available delivery details',
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:add')],
)
async def get_supplier_delivery_available_details(
    request: Request,
    query: Annotated[SupplierDeliveryAvailableDetailQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_detail_services(
        query_db,
        _current_partner_id(current_user),
        query,
    )
    logger.info('Get supplier available delivery details successfully')
    return ResponseUtil.success(rows=rows)


@supplier_portal_controller.get(
    '/delivery/available-plans',
    summary='Supplier available delivery plans',
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:add')],
)
async def get_supplier_delivery_available_plans(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_plan_services(
        query_db,
        _current_partner_id(current_user),
        query,
    )
    logger.info('Get supplier available delivery plans successfully')
    return ResponseUtil.success(rows=rows)


@supplier_portal_controller.post(
    '/delivery',
    summary='Supplier creates delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:add')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.INSERT)
async def add_supplier_delivery(
    request: Request,
    delivery: PurchaseSupplierDeliveryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delivery.created_at = datetime.now()
    result = await PurchaseSupplierDeliveryService.add_delivery_services(
        query_db, delivery, _current_partner_id(current_user), current_user.user.user_id
    )
    model = PurchaseSupplierDeliveryModel.model_validate(result, from_attributes=True)
    logger.info('Supplier created delivery successfully')
    return ResponseUtil.success(data=model, msg='鍙戣揣鎴愬姛')


@supplier_portal_controller.get(
    '/delivery/modify-request/{request_id}',
    summary='Supplier delivery modify request detail',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryModifyRequestModel],
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:query')],
)
async def get_supplier_delivery_modify_request(
    request: Request,
    request_id: Annotated[int, Path(description='Modify request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_delivery_modify_request_services(
        query_db,
        request_id,
        _current_partner_id(current_user),
    )
    logger.info('Get supplier delivery modify request successfully')
    return ResponseUtil.success(data=result)


@supplier_portal_controller.put(
    '/delivery/modify-request/{request_id}/confirm',
    summary='Supplier confirms delivery modify request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:edit')],
)
@Log(title='Supplier Delivery Modify Request', business_type=BusinessType.UPDATE)
async def confirm_supplier_delivery_modify_request(
    request: Request,
    request_id: Annotated[int, Path(description='Modify request ID')],
    payload: PurchaseSupplierDeliveryModifyActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.confirm_delivery_modify_request_services(
        query_db,
        request_id,
        _current_partner_id(current_user),
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier confirmed delivery modify request successfully')
    return ResponseUtil.success(msg='宸茬‘璁ゅ彂璐у崟淇敼')


@supplier_portal_controller.put(
    '/delivery/modify-request/{request_id}/reject',
    summary='Supplier rejects delivery modify request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:edit')],
)
@Log(title='Supplier Delivery Modify Request', business_type=BusinessType.UPDATE)
async def reject_supplier_delivery_modify_request(
    request: Request,
    request_id: Annotated[int, Path(description='Modify request ID')],
    payload: PurchaseSupplierDeliveryModifyActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.reject_delivery_modify_request_services(
        query_db,
        request_id,
        _current_partner_id(current_user),
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier rejected delivery modify request successfully')
    return ResponseUtil.success(msg='宸查┏鍥炲彂璐у崟淇敼')


@supplier_portal_controller.get(
    '/delivery/{delivery_id}',
    summary='Supplier delivery detail',
    response_model=DynamicResponseModel[PurchaseSupplierDeliveryModel],
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:query')],
)
async def get_supplier_delivery_detail(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_delivery_detail_services(
        query_db, delivery_id, _current_partner_id(current_user)
    )
    model = PurchaseSupplierDeliveryModel.model_validate(result, from_attributes=True) if result else None
    logger.info('Get supplier delivery detail successfully')
    return ResponseUtil.success(data=model)


@supplier_portal_controller.get(
    '/delivery-exception/list',
    summary='Supplier delivery exception list',
    response_model=PageResponseModel[PurchaseSupplierDeliveryExceptionModel],
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:list')],
)
async def get_supplier_delivery_exception_list(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryExceptionPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    query.partner_id = _current_partner_id(current_user)
    result = await PurchaseSupplierDeliveryService.get_delivery_exception_list_services(query_db, query, is_page=True)
    logger.info('Get supplier delivery exception list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_portal_controller.put(
    '/delivery/{delivery_id}',
    summary='Supplier updates delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:edit')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.UPDATE)
async def update_supplier_delivery(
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
        _current_partner_id(current_user),
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier updated delivery successfully')
    return ResponseUtil.success(msg='娣囶喗鏁奸幋鎰')


@supplier_portal_controller.put(
    '/delivery/{delivery_id}/cancel',
    summary='Supplier cancels delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:edit')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.UPDATE)
async def cancel_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.cancel_delivery_services(
        query_db, delivery_id, _current_partner_id(current_user), current_user.user.user_id
    )
    logger.info('Supplier cancelled delivery successfully')
    return ResponseUtil.success(msg='鍙栨秷鎴愬姛')


@supplier_portal_controller.delete(
    '/delivery/{delivery_id}',
    summary='Supplier deletes delivery',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:edit')],
)
@Log(title='Supplier Delivery', business_type=BusinessType.DELETE)
async def delete_supplier_delivery(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseSupplierDeliveryService.delete_supplier_delivery_services(
        query_db,
        delivery_id,
        _current_partner_id(current_user),
    )
    logger.info('Supplier deleted delivery successfully')
    return ResponseUtil.success(msg='鍒犻櫎鎴愬姛')


@supplier_portal_controller.get(
    '/inbound/list',
    summary='Supplier inbound result list',
    response_model=PageResponseModel[MaterialInboundModel],
    dependencies=[UserInterfaceAuthDependency('supplier:inbound:list')],
)
async def get_supplier_inbound_list(
    request: Request,
    query: Annotated[MaterialInboundPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierDeliveryService.get_supplier_inbound_list_services(
        query_db, query, _current_partner_id(current_user), is_page=True
    )
    logger.info('Get supplier inbound result list successfully')
    return ResponseUtil.success(model_content=result)
