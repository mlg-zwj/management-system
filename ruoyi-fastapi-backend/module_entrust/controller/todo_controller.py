"""
加工商待办 Controller
"""
from typing import Annotated

from fastapi import Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from module_admin.entity.vo.user_vo import CurrentUserModel
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel
from module_entrust.entity.vo.supplier_todo_vo import (
    SupplierTodoCompleteModel,
    FollowupRespondModel,
    SupplierTodoQueryModel,
)
from module_entrust.service.supplier_service import SupplierService
from module_entrust.service.todo_service import SupplierTodoService
from utils.response_util import ResponseUtil

todo_controller = APIRouterPro(
    prefix='/entrust/todo',
    order_num=14,
    tags=['委外管理-加工商待办'],
    dependencies=[PreAuthDependency()],
)


async def _resolve_supplier_id(db: AsyncSession, current_user: CurrentUserModel) -> int:
    """获取当前登录用户的加工方ID"""
    user_id = current_user.user.user_id if current_user.user else None
    partner_id = current_user.user.partner_id if current_user.user else None
    supplier = await SupplierService.resolve_supplier_for_user(db, user_id, partner_id)
    if not supplier:
        from exceptions.exception import ServiceException
        raise ServiceException('当前用户未关联加工方，无法使用待办功能')
    return supplier.id


@todo_controller.get(
    '/list',
    summary='获取加工商待办列表',
    response_model=PageResponseModel,
)
async def get_todo_list(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    status: Annotated[str | None, Query()] = None,
    todo_type: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    supplier_id = await _resolve_supplier_id(query_db, current_user)
    result = await SupplierTodoService.list_todos(
        query_db,
        supplier_id,
        status=status,
        todo_type=todo_type,
        page_num=page_num,
        page_size=page_size,
    )
    return ResponseUtil.success(rows=result['rows'], dict_content={'total': result['total']})


@todo_controller.get(
    '/stats',
    summary='获取待办统计',
    response_model=DataResponseModel,
)
async def get_todo_stats(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    supplier_id = await _resolve_supplier_id(query_db, current_user)
    stats = await SupplierTodoService.get_todo_stats(query_db, supplier_id)
    return ResponseUtil.success(data=stats.model_dump(by_alias=True))


@todo_controller.post(
    '/ack-bell',
    summary='铃铛已读（角标清零）',
    response_model=DataResponseModel,
)
async def ack_todo_bell(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    supplier_id = await _resolve_supplier_id(query_db, current_user)
    count = await SupplierTodoService.ack_bell(query_db, supplier_id)
    await query_db.commit()
    return ResponseUtil.success(data={'marked': count}, msg='已读')


@todo_controller.post(
    '/{todo_id}/complete',
    summary='完成待办',
    response_model=DataResponseModel,
)
async def complete_todo(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    todo_id: Annotated[int, Path()],
    body: SupplierTodoCompleteModel,
):
    supplier_id = await _resolve_supplier_id(query_db, current_user)
    await SupplierTodoService.complete_todo(
        query_db,
        todo_id,
        supplier_id,
        response_data=body.normalized_response_data(),
    )
    await query_db.commit()
    return ResponseUtil.success(msg='待办已完成')


@todo_controller.post(
    '/{todo_id}/start',
    summary='开始处理待办',
    response_model=DataResponseModel,
)
async def start_todo(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    todo_id: Annotated[int, Path()],
):
    from module_entrust.service.todo_service import _todo_to_dict

    supplier_id = await _resolve_supplier_id(query_db, current_user)
    todo = await SupplierTodoService.start_todo(query_db, todo_id, supplier_id)
    await query_db.commit()
    return ResponseUtil.success(data=_todo_to_dict(todo), msg='已开始处理')


@todo_controller.post(
    '/{todo_id}/respond-followup',
    summary='催单回复（选择是否影响交期）',
    response_model=DataResponseModel,
)
async def respond_followup(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    todo_id: Annotated[int, Path()],
    body: FollowupRespondModel,
):
    supplier_id = await _resolve_supplier_id(query_db, current_user)
    await SupplierTodoService.respond_followup_todo(
        query_db,
        todo_id,
        supplier_id,
        affects_delivery=body.affects_delivery,
        new_delivery_date=body.new_delivery_date,
        remark=body.remark,
    )
    await query_db.commit()
    return ResponseUtil.success(msg='催单回复已提交')
