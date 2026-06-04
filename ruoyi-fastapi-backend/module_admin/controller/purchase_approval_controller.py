from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_approval_vo import PurchaseApprovalActionModel, PurchaseApprovalTodoQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_approval_service import PurchaseApprovalService
from utils.response_util import ResponseUtil

purchase_approval_controller = APIRouterPro(
    prefix='/purchase/approval',
    order_num=21,
    tags=['Purchase Management - Purchase Approval'],
    dependencies=[PreAuthDependency()],
)


@purchase_approval_controller.get(
    '/todo/list',
    summary='Get purchase approval todo list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('purchase:approval:list')],
)
async def get_purchase_approval_todo_list(
    request: Request,
    query: Annotated[PurchaseApprovalTodoQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseApprovalService.get_todo_list_services(
        query_db,
        query,
        current_user.user.user_id,
        bool(current_user.user.admin),
    )
    return ResponseUtil.success(model_content=result)


@purchase_approval_controller.post(
    '/approve',
    summary='Approve purchase approval task',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:approve')],
)
async def approve_purchase_approval_task(
    request: Request,
    action_model: PurchaseApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseApprovalService.approve_task_services(
        query_db,
        action_model,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
        bool(current_user.user.admin),
    )
    return ResponseUtil.success(msg='处理成功')


@purchase_approval_controller.post(
    '/reject',
    summary='Reject purchase approval task',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:approve')],
)
async def reject_purchase_approval_task(
    request: Request,
    action_model: PurchaseApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseApprovalService.reject_task_services(
        query_db,
        action_model,
        current_user.user.user_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None),
        bool(current_user.user.admin),
    )
    return ResponseUtil.success(msg='处理成功')


@purchase_approval_controller.get(
    '/task/{task_id}',
    summary='Get purchase approval task detail',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:list')],
)
async def get_purchase_approval_task_detail(
    request: Request,
    task_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    data = await PurchaseApprovalService.get_task_detail_services(
        query_db,
        task_id,
        current_user.user.user_id,
        bool(current_user.user.admin),
    )
    return ResponseUtil.success(data=data)


@purchase_approval_controller.get(
    '/request/{request_id}',
    summary='Get purchase approval request detail',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:list')],
)
async def get_purchase_approval_request_detail(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    data = await PurchaseApprovalService.get_request_detail_services(
        query_db,
        request_id,
        current_user.user.user_id,
        bool(current_user.user.admin),
    )
    return ResponseUtil.success(data=data)
