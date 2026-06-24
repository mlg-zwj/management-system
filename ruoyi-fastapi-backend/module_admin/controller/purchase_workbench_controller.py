from typing import Annotated

from fastapi import Path, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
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
from module_admin.service.procurement_agent_intake_task_sync_service import (
    ProcurementAgentIntakeTaskSyncService,
)
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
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
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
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
        auto_route=body.autoRoute,
    )
    logger.info('Confirm purchase workbench split successfully')
    routed_count = len([item for item in result.auto_route_results if item.status == 'routed'])
    manual_count = len([item for item in result.auto_route_results if item.status in {'failed', 'blocked', 'manual_review'}])
    if routed_count and manual_count:
        msg = f'拆单已提交，已自动路由 {routed_count} 个分组，{manual_count} 个分组需人工处理'
    elif routed_count:
        msg = f'拆单已提交，已自动路由 {routed_count} 个分组'
    elif manual_count:
        msg = '拆单已提交，自动路由未完成，请查看分组处理结果'
    else:
        msg = '拆单已提交'
    return ResponseUtil.success(data=result, msg=msg)


@purchase_workbench_controller.post(
    '/agent-tasks/reconcile',
    summary='Reconcile Agent buyer procurement intake tasks with ERP purchase requests',
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def reconcile_purchase_workbench_agent_tasks(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurementAgentIntakeTaskSyncService.reconcile_agent_tasks(query_db)
    logger.info('Reconcile purchase workbench Agent tasks successfully')
    return ResponseUtil.success(data=result)
