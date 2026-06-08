from typing import Annotated

from fastapi import Path, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionSplitSubmitResultModel
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchNodeHistoryModel,
    PurchaseWorkbenchOverviewRowModel,
    PurchaseWorkbenchSplitConfirmModel,
    PurchaseWorkbenchSplitDetailModel,
    PurchaseWorkbenchSplitRowModel,
    PurchaseWorkbenchSummaryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_workbench_controller = APIRouterPro(
    prefix='/purchase/workbench',
    order_num=19,
    tags=['Purchase Management - Workbench'],
    dependencies=[PreAuthDependency()],
)


@purchase_workbench_controller.get(
    '/summary',
    summary='Get purchase workbench summary',
    response_model=DataResponseModel[PurchaseWorkbenchSummaryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_summary(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    summary = await PurchaseWorkbenchService.get_summary_services(query_db)
    logger.info('Get purchase workbench summary successfully')
    return ResponseUtil.success(data=summary)


@purchase_workbench_controller.get(
    '/overview/list',
    summary='Get mold-level purchase overview rows',
    response_model=DataResponseModel[list[PurchaseWorkbenchOverviewRowModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_overview_rows(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await PurchaseWorkbenchService.list_mold_overview_rows_services(query_db)
    logger.info('Get purchase workbench overview rows successfully')
    return ResponseUtil.success(data=rows)


@purchase_workbench_controller.get(
    '/overview/history/{mold_id}/{node_code}',
    summary='Get mold node history records',
    response_model=DataResponseModel[PurchaseWorkbenchNodeHistoryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_node_history(
    request: Request,
    mold_id: Annotated[int, Path(description='Mold id')],
    node_code: Annotated[str, Path(description='Node code')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    history = await PurchaseWorkbenchService.get_mold_node_history_services(query_db, mold_id=mold_id, node_code=node_code)
    logger.info('Get purchase workbench node history successfully')
    return ResponseUtil.success(data=history)


@purchase_workbench_controller.get(
    '/split/list',
    summary='Get split workbench rows',
    response_model=DataResponseModel[list[PurchaseWorkbenchSplitRowModel]],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_split_rows(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(query_db)
    logger.info('Get purchase workbench split rows successfully')
    return ResponseUtil.success(data=rows)


@purchase_workbench_controller.get(
    '/split/{request_id}',
    summary='Get split workbench detail',
    response_model=DataResponseModel[PurchaseWorkbenchSplitDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_split_detail(
    request: Request,
    request_id: Annotated[int, Path(description='Purchase request id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail = await PurchaseWorkbenchService.get_split_workbench_detail_services(query_db, request_id)
    logger.info('Get purchase workbench split detail successfully')
    return ResponseUtil.success(data=detail)


@purchase_workbench_controller.post(
    '/split/confirm',
    summary='Confirm split workbench result and save decision groups',
    response_model=DataResponseModel[PurchaseDecisionSplitSubmitResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:add')],
)
async def confirm_purchase_workbench_split(
    request: Request,
    body: PurchaseWorkbenchSplitConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseWorkbenchService.confirm_split_workbench_services(
        query_db,
        request_id=body.requestId,
        assignments=body.assignments,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
    )
    await _push_split_groups_to_procurement_agent(query_db, result)
    logger.info('Confirm purchase workbench split successfully')
    return ResponseUtil.success(data=result, msg='拆单已提交，请进入采购决策')


async def _push_split_groups_to_procurement_agent(
    query_db: AsyncSession,
    result: PurchaseDecisionSplitSubmitResultModel,
) -> None:
    for group in result.groups:
        group_id = int(group.group_id)
        try:
            detail = await PurchaseDecisionService.get_group_detail_services(query_db, group_id)
            await ProcurementAiAdapter.push_decision_group_task(
                detail=detail,
                order_type='quote',
                request_key=f'erp-split:{result.request_id}:{group_id}:quote',
            )
        except ServiceException as exc:
            logger.warning(f'Push split quote task to procurement AI failed, group_id={group_id}: {exc.message or exc}')
        except Exception as exc:
            logger.warning(f'Push split quote task to procurement AI failed, group_id={group_id}: {exc}')
