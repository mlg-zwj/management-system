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
from module_admin.entity.vo.purchase_request_detail_vo import (
    DeletePurchaseRequestDetailModel,
    PurchaseRequestDetailModel,
    PurchaseRequestDetailPageQueryModel,
)
from module_admin.entity.vo.purchase_request_supplier_candidate_vo import (
    PurchaseRequestSupplierCandidateModel,
    PurchaseRequestSupplierDecisionConfirmModel,
    PurchaseRequestSupplierDecisionModel,
    PurchaseRequestSupplierDecisionResultModel,
    PurchaseRequestSupplierMatchResultModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_supplier_match_service import PurchaseRequestSupplierMatchService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_request_detail_controller = APIRouterPro(
    prefix='/purchase/request/detail',
    order_num=21,
    tags=['Purchase Management - Purchase Request Detail'],
    dependencies=[PreAuthDependency()],
)


@purchase_request_detail_controller.get(
    '/list',
    summary='Get purchase request detail list',
    response_model=PageResponseModel[PurchaseRequestDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:list')],
)
async def get_purchase_request_detail_list(
    request: Request,
    purchase_request_detail_page_query: Annotated[PurchaseRequestDetailPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_request_detail_page_query_result = await PurchaseRequestDetailService.get_purchase_request_detail_list_services(
        query_db, purchase_request_detail_page_query, is_page=True
    )
    logger.info('Get purchase request detail list successfully')
    return ResponseUtil.success(model_content=purchase_request_detail_page_query_result)


@purchase_request_detail_controller.post(
    '',
    summary='Add purchase request detail',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:add')],
)
@Log(title='Purchase Request Detail', business_type=BusinessType.INSERT)
async def add_purchase_request_detail(
    request: Request,
    add_purchase_request_detail: PurchaseRequestDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_purchase_request_detail.created_by = current_user.user.user_id
    add_purchase_request_detail.created_at = datetime.now()
    await PurchaseRequestDetailService.add_purchase_request_detail_services(query_db, add_purchase_request_detail)
    logger.info('Add purchase request detail successfully')
    return ResponseUtil.success(msg='鏂板鎴愬姛')


@purchase_request_detail_controller.put(
    '',
    summary='Edit purchase request detail',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:edit')],
)
@Log(title='Purchase Request Detail', business_type=BusinessType.UPDATE)
async def edit_purchase_request_detail(
    request: Request,
    edit_purchase_request_detail: PurchaseRequestDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_purchase_request_detail.updated_at = datetime.now()
    edit_purchase_request_detail.updated_by = current_user.user.user_id
    await PurchaseRequestDetailService.edit_purchase_request_detail_services(query_db, edit_purchase_request_detail)
    logger.info('Edit purchase request detail successfully')
    return ResponseUtil.success(msg='淇敼鎴愬姛')


@purchase_request_detail_controller.delete(
    '/{purchase_request_detail_ids}',
    summary='Delete purchase request detail',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:remove')],
)
@Log(title='Purchase Request Detail', business_type=BusinessType.DELETE)
async def delete_purchase_request_detail(
    request: Request,
    purchase_request_detail_ids: Annotated[str, Path(description='Purchase request detail IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_purchase_request_detail = DeletePurchaseRequestDetailModel(ids=purchase_request_detail_ids)
    await PurchaseRequestDetailService.delete_purchase_request_detail_services(query_db, delete_purchase_request_detail)
    logger.info('Delete purchase request detail successfully')
    return ResponseUtil.success(msg='鍒犻櫎鎴愬姛')


@purchase_request_detail_controller.get(
    '/{purchase_request_detail_id}',
    summary='Get purchase request detail',
    response_model=DynamicResponseModel[PurchaseRequestDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:query')],
)
async def query_detail_purchase_request_detail(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='Purchase request detail ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_request_detail = await PurchaseRequestDetailService.get_purchase_request_detail_detail_services(
        query_db, purchase_request_detail_id
    )
    logger.info('Get purchase request detail successfully')
    return ResponseUtil.success(data=purchase_request_detail)


@purchase_request_detail_controller.post(
    '/{purchase_request_detail_id}/supplier-match',
    summary='Match supplier candidates for purchase request detail',
    response_model=DataResponseModel[PurchaseRequestSupplierMatchResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:edit')],
)
@Log(title='Purchase Request Detail Supplier Match', business_type=BusinessType.UPDATE)
async def match_purchase_request_detail_suppliers(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='Purchase request detail ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseRequestSupplierMatchService.match_request_detail_services(
        query_db,
        purchase_request_detail_id,
        operator_id=current_user.user.user_id,
    )
    logger.info('Match purchase request detail suppliers successfully')
    return ResponseUtil.success(msg='渚涘簲鍟嗗尮閰嶅畬鎴?', data=result)


@purchase_request_detail_controller.get(
    '/{purchase_request_detail_id}/supplier-candidate/list',
    summary='Get supplier candidate list for purchase request detail',
    response_model=DataResponseModel[list[PurchaseRequestSupplierCandidateModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:query')],
)
async def list_purchase_request_detail_supplier_candidates(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='Purchase request detail ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await PurchaseRequestSupplierMatchService.list_candidates_by_detail_services(
        query_db, purchase_request_detail_id
    )
    logger.info('List purchase request detail supplier candidates successfully')
    return ResponseUtil.success(data=rows)


@purchase_request_detail_controller.get(
    '/{purchase_request_detail_id}/supplier-decision/list',
    summary='Get supplier decision history for purchase request detail',
    response_model=DataResponseModel[list[PurchaseRequestSupplierDecisionModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:query')],
)
async def list_purchase_request_detail_supplier_decisions(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='Purchase request detail ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await PurchaseRequestSupplierMatchService.list_decisions_by_detail_services(query_db, purchase_request_detail_id)
    logger.info('List purchase request detail supplier decisions successfully')
    return ResponseUtil.success(data=rows)


@purchase_request_detail_controller.post(
    '/{purchase_request_detail_id}/supplier-confirm',
    summary='Confirm final supplier for purchase request detail',
    response_model=DataResponseModel[PurchaseRequestSupplierDecisionResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:edit')],
)
@Log(title='Purchase Request Detail Supplier Decision', business_type=BusinessType.UPDATE)
async def confirm_purchase_request_detail_supplier(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='Purchase request detail ID')],
    confirm_model: PurchaseRequestSupplierDecisionConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseRequestSupplierMatchService.confirm_request_detail_supplier_services(
        query_db,
        purchase_request_detail_id,
        confirm_model,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    logger.info('Confirm purchase request detail supplier successfully')
    return ResponseUtil.success(msg='供应商确认成功', data=result)
