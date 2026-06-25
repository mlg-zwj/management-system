from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionConfirmResultModel,
    PurchaseDecisionDetailModel,
    PurchaseDecisionGroupInquirySendModel,
    PurchaseDecisionGroupInquirySendResultModel,
    PurchaseDecisionHardwareQuoteSubmitModel,
    PurchaseDecisionHardwareQuoteSubmitResultModel,
    PurchaseDecisionRoutePreviewModel,
    PurchaseDecisionRowModel,
    PurchaseDecisionSupplierInquirySendModel,
    PurchaseDecisionSupplierInquirySendResultModel,
)
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateResultModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_decision_controller = APIRouterPro(
    prefix='/purchase/decision',
    order_num=20,
    tags=['Purchase Management - Decision'],
    dependencies=[PreAuthDependency()],
)


@purchase_decision_controller.get(
    '/list',
    summary='Get purchase decision groups',
    response_model=DataResponseModel[list[PurchaseDecisionRowModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def list_purchase_decision_groups(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    mold_no: Annotated[str | None, Query(alias='moldNo', description='Mold no')] = None,
) -> Response:
    rows = await PurchaseDecisionService.list_group_rows_services(query_db, mold_no=mold_no)
    logger.info('List purchase decision groups successfully')
    return ResponseUtil.success(data=rows)


@purchase_decision_controller.get(
    '/{group_id}',
    summary='Get purchase decision detail',
    response_model=DataResponseModel[PurchaseDecisionDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_decision_detail(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: Annotated[int | None, Query(alias='supplierId', description='Preview supplier ID')] = None,
) -> Response:
    detail = await PurchaseDecisionService.get_group_detail_services(query_db, group_id, preview_supplier_id=supplier_id)
    logger.info('Get purchase decision detail successfully')
    return ResponseUtil.success(data=detail)


@purchase_decision_controller.get(
    '/{group_id}/route-preview',
    summary='Preview purchase decision route',
    response_model=DataResponseModel[PurchaseDecisionRoutePreviewModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def preview_purchase_decision_route(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_ids: Annotated[list[int] | None, Query(alias='supplierIds', description='Candidate supplier IDs')] = None,
) -> Response:
    result = await PurchaseDecisionService.preview_group_route_services(
        query_db,
        group_id=group_id,
        supplier_ids=supplier_ids,
    )
    logger.info('Preview purchase decision route successfully')
    return ResponseUtil.success(data=result)


@purchase_decision_controller.post(
    '/{group_id}/confirm',
    summary='Confirm purchase decision group',
    response_model=DataResponseModel[PurchaseDecisionConfirmResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
async def confirm_purchase_decision_group(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    body: PurchaseDecisionConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseDecisionService.confirm_group_decision_services(
        query_db,
        group_id=group_id,
        payload=body,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Confirm purchase decision group successfully')
    return ResponseUtil.success(data=result, msg='采购决策已确认')


@purchase_decision_controller.post(
    '/{group_id}/hardware-quote',
    summary='Submit hardware quote for price approval',
    response_model=DataResponseModel[PurchaseDecisionHardwareQuoteSubmitResultModel],
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:edit')],
)
async def submit_hardware_quote_for_approval(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    body: PurchaseDecisionHardwareQuoteSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseDecisionService.submit_hardware_quote_for_approval_services(
        query_db,
        group_id=group_id,
        payload=body,
        operator_id=current_user.user.user_id,
    )
    logger.info('Submit hardware quote approval successfully')
    return ResponseUtil.success(data=result, msg='五金报价已提交审批')


@purchase_decision_controller.post(
    '/{group_id}/inquiry',
    summary='Send group inquiry to ERP-generated candidate suppliers',
    response_model=DataResponseModel[PurchaseDecisionGroupInquirySendResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def send_group_inquiry_from_decision_group(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    body: PurchaseDecisionGroupInquirySendModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseDecisionService.send_group_inquiry_services(
        query_db,
        group_id=group_id,
        payload=body,
        operator_id=current_user.user.user_id,
    )
    sync_result = await PurchaseDecisionService.sync_group_inquiry_to_agent_services(
        query_db,
        group_id=group_id,
        operator_id=current_user.user.user_id,
    )
    logger.info(
        'Group inquiry synced to procurement AI successfully: '
        f'group_id={group_id}, notification_count={sync_result.get("notificationCount", 0)}'
    )
    logger.info('Send group inquiry from decision group successfully')
    return ResponseUtil.success(data=result, msg='询价已发布给候选供应商')


@purchase_decision_controller.post(
    '/{group_id}/send-inquiry',
    summary='Send supplier inquiry from decision group',
    response_model=DataResponseModel[PurchaseDecisionSupplierInquirySendResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def send_supplier_inquiry_from_decision_group(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    body: PurchaseDecisionSupplierInquirySendModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseDecisionService.send_supplier_inquiry_services(
        query_db,
        group_id=group_id,
        payload=body,
        operator_id=current_user.user.user_id,
    )
    logger.info('Send supplier inquiry from decision group successfully')
    return ResponseUtil.success(data=result, msg='询价已发送给供应商')


@purchase_decision_controller.post(
    '/{group_id}/create-order',
    summary='Create purchase order from decision group',
    response_model=DataResponseModel[PurchaseOrderBatchCreateResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
async def create_purchase_order_from_decision_group(
    request: Request,
    group_id: Annotated[int, Path(description='Split group ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseDecisionService.create_purchase_order_from_group_services(
        query_db,
        group_id=group_id,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    await _push_created_order_to_procurement_agent(query_db, group_id, result)
    logger.info('Create purchase order from decision group successfully')
    return ResponseUtil.success(
        data=result,
        msg='采购订单已生成' if int(result.order_count or 0) > 0 else '已使用闲置料，无需生成采购订单',
    )


async def _push_created_order_to_procurement_agent(
    query_db: AsyncSession,
    group_id: int,
    result: PurchaseOrderBatchCreateResultModel,
) -> None:
    if int(result.order_count or 0) <= 0 or not result.orders:
        return
    first_order = result.orders[0]
    try:
        detail = await PurchaseDecisionService.get_group_detail_services(query_db, group_id)
        await ProcurementAiAdapter.push_decision_group_task(
            detail=detail,
            order_type='purchase',
            request_key=f'erp-purchase-order:{first_order.order_id}:purchase',
            external_order_id=first_order.order_id,
            order_no=first_order.order_no,
            price_status='priced',
            extra_payload={
                'purchaseOrderId': first_order.order_id,
                'purchaseOrderNo': first_order.order_no,
                'totalAmount': first_order.total_amount,
            },
        )
    except ServiceException as exc:
        logger.warning(f'Push purchase order task to procurement AI failed, group_id={group_id}: {exc.message or exc}')
    except Exception as exc:
        logger.warning(f'Push purchase order task to procurement AI failed, group_id={group_id}: {exc}')
