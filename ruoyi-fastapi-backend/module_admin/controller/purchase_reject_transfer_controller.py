from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_reject_transfer_vo import (
    PurchaseRejectTransferConfirmModel,
    PurchaseRejectTransferTaskModel,
    PurchaseRejectTransferTaskPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService
from utils.response_util import ResponseUtil

purchase_reject_transfer_controller = APIRouterPro(
    prefix='/purchase/reject-transfer',
    order_num=22,
    tags=['Purchase Management - Reject Transfer'],
    dependencies=[PreAuthDependency()],
)


@purchase_reject_transfer_controller.get(
    '/list',
    response_model=PageResponseModel[PurchaseRejectTransferTaskModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def list_reject_transfer_tasks(
    request: Request,
    query: Annotated[PurchaseRejectTransferTaskPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseRejectTransferService.list_tasks_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@purchase_reject_transfer_controller.get(
    '/{task_id}',
    response_model=DataResponseModel[PurchaseRejectTransferTaskModel],
    dependencies=[UserInterfaceAuthDependency('purchase:order:list')],
)
async def get_reject_transfer_task(
    request: Request,
    task_id: Annotated[int, Path()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseRejectTransferService.get_task_detail_services(query_db, task_id)
    return ResponseUtil.success(data=result)


@purchase_reject_transfer_controller.post(
    '/{task_id}/confirm',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:order:edit')],
)
async def confirm_reject_transfer(
    request: Request,
    task_id: Annotated[int, Path()],
    payload: PurchaseRejectTransferConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    payload.task_id = task_id
    await PurchaseRejectTransferService.confirm_transfer_services(
        query_db,
        payload,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg='转单成功')
