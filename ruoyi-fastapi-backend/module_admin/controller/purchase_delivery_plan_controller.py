from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import ResponseBaseModel
from module_admin.entity.vo.purchase_delivery_plan_vo import (
    OutsourceDeliveryCompanyConfirmModel,
    OutsourceDeliveryReceiptModel,
    PurchaseDeliveryPlanPageQueryModel,
    PurchaseDeliveryPlanSplitModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
from utils.response_util import ResponseUtil

purchase_delivery_plan_controller = APIRouterPro(
    prefix='/purchase/delivery-plan',
    order_num=23,
    tags=['Purchase Management - Delivery Plan'],
    dependencies=[PreAuthDependency()],
)


@purchase_delivery_plan_controller.get(
    '/list',
    summary='Get purchase delivery plan list',
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:list')],
)
async def get_purchase_delivery_plan_list(
    request: Request,
    query: Annotated[PurchaseDeliveryPlanPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseDeliveryPlanService.get_plan_list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@purchase_delivery_plan_controller.post(
    '/split',
    summary='Split purchase order detail into delivery plans',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:edit')],
)
@Log(title='Purchase Delivery Plan', business_type=BusinessType.INSERT)
async def split_purchase_delivery_plan(
    request: Request,
    payload: PurchaseDeliveryPlanSplitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.split_order_detail_services(query_db, payload, current_user.user.user_id)
    return ResponseUtil.success(msg='送货计划已生成')


@purchase_delivery_plan_controller.post(
    '/processor-receipt',
    summary='Processor confirms direct-to-outsource receipt',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:processorReceipt')],
)
@Log(title='Outsource Delivery Receipt', business_type=BusinessType.INSERT)
async def processor_receipt_purchase_delivery_plan(
    request: Request,
    payload: OutsourceDeliveryReceiptModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.processor_receipt_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg='委外商收货已确认')


@purchase_delivery_plan_controller.post(
    '/company-confirm',
    summary='Company confirms direct-to-outsource receipt',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:companyConfirm')],
)
@Log(title='Outsource Delivery Company Confirm', business_type=BusinessType.INSERT)
async def company_confirm_purchase_delivery_plan(
    request: Request,
    payload: OutsourceDeliveryCompanyConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.company_confirm_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg='本公司复核成功')
