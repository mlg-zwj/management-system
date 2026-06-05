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
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.entity.vo.entrust_arrival_confirm_vo import (
    EntrustArrivalConfirmDetailModel,
    EntrustArrivalConfirmPageQueryModel,
    EntrustArrivalConfirmRowModel,
    EntrustArrivalConfirmSubmitModel,
    EntrustArrivalConfirmSubmitResultModel,
    EntrustInboundConfirmModel,
    EntrustInboundConfirmResultModel,
)
from module_entrust.service.entrust_arrival_confirm_service import EntrustArrivalConfirmService
from utils.log_util import logger
from utils.response_util import ResponseUtil

entrust_arrival_confirm_controller = APIRouterPro(
    prefix='/entrust/arrival-confirm',
    order_num=14,
    tags=['委外管理-到货确认'],
    dependencies=[PreAuthDependency()],
)


@entrust_arrival_confirm_controller.get(
    '/list',
    summary='委外成品到货确认列表',
    response_model=PageResponseModel[EntrustArrivalConfirmRowModel],
    dependencies=[UserInterfaceAuthDependency('entrust:arrivalConfirm:list')],
)
async def list_entrust_arrival_confirm(
    request: Request,
    query: Annotated[EntrustArrivalConfirmPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await EntrustArrivalConfirmService.list_arrival_shipments_services(query_db, query, is_page=True)
    logger.info('Get entrust arrival confirm list successfully')
    return ResponseUtil.success(model_content=result)


@entrust_arrival_confirm_controller.get(
    '/suppliers',
    summary='加工方下拉选项',
    dependencies=[UserInterfaceAuthDependency('entrust:arrivalConfirm:list')],
)
async def list_entrust_arrival_suppliers(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await EntrustArrivalConfirmService.list_supplier_options(query_db)
    return ResponseUtil.success(data=rows)


@entrust_arrival_confirm_controller.get(
    '/inbound-pending',
    summary='待入库发货单列表（供仓储使用）',
    dependencies=[UserInterfaceAuthDependency('material:inbound:add')],
)
async def list_pending_inbound_shipments(
    supplier_id: Annotated[int | None, Query(description='加工商ID')] = None,
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
) -> Response:
    rows = await EntrustArrivalConfirmService.list_pending_inbound_shipments(query_db, supplier_id)
    return ResponseUtil.success(rows=rows, dict_content={'total': len(rows)})


@entrust_arrival_confirm_controller.get(
    '/inbound-pending/{shipment_id}/lines',
    summary='待入库发货明细行（供仓储使用）',
    dependencies=[UserInterfaceAuthDependency('material:inbound:add')],
)
async def get_pending_inbound_lines(
    shipment_id: Annotated[int, Path(description='发货单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    try:
        rows = await EntrustArrivalConfirmService.get_pending_inbound_lines(query_db, shipment_id)
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(rows=rows, dict_content={'total': len(rows)})


@entrust_arrival_confirm_controller.get(
    '/{shipment_id}',
    summary='委外成品到货确认详情',
    response_model=DynamicResponseModel[EntrustArrivalConfirmDetailModel],
    dependencies=[UserInterfaceAuthDependency('entrust:arrivalConfirm:list')],
)
async def get_entrust_arrival_confirm_detail(
    shipment_id: Annotated[int, Path(description='发货单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await EntrustArrivalConfirmService.get_arrival_shipment_detail_services(query_db, shipment_id)
    logger.info('Get entrust arrival confirm detail successfully')
    return ResponseUtil.success(data=result)


@entrust_arrival_confirm_controller.post(
    '/{shipment_id}/confirm',
    summary='提交委外到货确认',
    response_model=DynamicResponseModel[EntrustArrivalConfirmSubmitResultModel],
    dependencies=[UserInterfaceAuthDependency('entrust:arrivalConfirm:confirm')],
)
@Log(title='委外到货确认', business_type=BusinessType.INSERT)
async def confirm_entrust_arrival(
    request: Request,
    shipment_id: Annotated[int, Path(description='发货单ID')],
    payload: EntrustArrivalConfirmSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await EntrustArrivalConfirmService.confirm_arrival_services(
            query_db,
            shipment_id=shipment_id,
            payload=payload,
            operator_id=current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    logger.info('Confirm entrust arrival successfully')
    return ResponseUtil.success(data=result, msg='到货确认成功')


@entrust_arrival_confirm_controller.post(
    '/{shipment_id}/confirm-inbound',
    summary='仓储入库确认',
    response_model=DynamicResponseModel[EntrustInboundConfirmResultModel],
    dependencies=[UserInterfaceAuthDependency('entrust:arrivalConfirm:inbound')],
)
@Log(title='委外仓储入库', business_type=BusinessType.INSERT)
async def confirm_entrust_inbound(
    request: Request,
    shipment_id: Annotated[int, Path(description='发货单ID')],
    payload: EntrustInboundConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await EntrustArrivalConfirmService.confirm_inbound_services(
            query_db,
            shipment_id=shipment_id,
            payload=payload,
            operator_id=current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    logger.info('Confirm entrust inbound successfully')
    return ResponseUtil.success(data=result, msg='入库确认成功')
