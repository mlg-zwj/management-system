from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel
from module_admin.entity.vo.purchase_arrival_confirm_vo import (
    PurchaseArrivalConfirmDetailModel,
    PurchaseArrivalConfirmPageQueryModel,
    PurchaseArrivalConfirmRowModel,
    PurchaseArrivalConfirmSubmitModel,
    PurchaseArrivalConfirmSubmitResultModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_arrival_confirm_service import PurchaseArrivalConfirmService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_arrival_confirm_controller = APIRouterPro(
    prefix='/purchase/arrival-confirm',
    order_num=24,
    tags=['Purchase Management - Arrival Confirm'],
    dependencies=[PreAuthDependency()],
)


@purchase_arrival_confirm_controller.get(
    '/list',
    summary='Get arrival confirm delivery list',
    response_model=PageResponseModel[PurchaseArrivalConfirmRowModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:list')],
)
async def get_purchase_arrival_confirm_list(
    request: Request,
    query: Annotated[PurchaseArrivalConfirmPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseArrivalConfirmService.list_arrival_delivery_services(query_db, query, is_page=True)
    logger.info('Get purchase arrival confirm list successfully')
    return ResponseUtil.success(model_content=result)


@purchase_arrival_confirm_controller.get(
    '/{delivery_id}',
    summary='Get arrival confirm delivery detail',
    response_model=DynamicResponseModel[PurchaseArrivalConfirmDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:query')],
)
async def get_purchase_arrival_confirm_detail(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseArrivalConfirmService.get_arrival_delivery_detail_services(query_db, delivery_id)
    logger.info('Get purchase arrival confirm detail successfully')
    return ResponseUtil.success(data=result)


@purchase_arrival_confirm_controller.post(
    '/{delivery_id}/confirm',
    summary='Confirm supplier delivery arrival',
    response_model=DynamicResponseModel[PurchaseArrivalConfirmSubmitResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:supplierDelivery:inbound')],
)
@Log(title='Supplier Delivery Arrival Confirm', business_type=BusinessType.INSERT)
async def confirm_purchase_arrival(
    request: Request,
    delivery_id: Annotated[int, Path(description='Delivery ID')],
    payload: PurchaseArrivalConfirmSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseArrivalConfirmService.confirm_arrival_services(
        query_db,
        delivery_id=delivery_id,
        payload=payload,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Confirm purchase arrival successfully')
    return ResponseUtil.success(data=result, msg='到货确认成功')
