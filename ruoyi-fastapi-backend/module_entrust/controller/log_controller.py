"""操作日志控制器"""
from typing import Annotated, Optional
from fastapi import Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from module_admin.entity.vo.user_vo import CurrentUserModel
from utils.response_util import ResponseUtil
from module_entrust.service.operation_log_service import OperationLogService
from module_entrust.entity.do.entrust_do import EntrustSupplier


log_controller = APIRouterPro(
    prefix='/entrust/log',
    order_num=20,
    tags=['委外管理-操作日志'],
    dependencies=[PreAuthDependency()],
)


@log_controller.get('/list', summary='全局日志列表')
async def get_log_list(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Query(default=None, description='工单ID'),
    action: str = Query(default=None, description='操作类型'),
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    user_id = current_user.user.user_id
    sup = (await query_db.execute(
        select(EntrustSupplier).where(EntrustSupplier.user_id == user_id)
    )).scalar_one_or_none()
    supplier_user_id = user_id if sup else None

    rows, total = await OperationLogService.get_all_logs(
        query_db,
        order_id=order_id,
        action=action,
        supplier_user_id=supplier_user_id,
        page_num=page_num,
        page_size=page_size,
    )
    return ResponseUtil.success(rows=rows, dict_content={'total': total})


@log_controller.get('/order/{order_id}', summary='工单操作日志时间线')
async def get_order_logs(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Path(..., description='工单ID'),
):
    rows = await OperationLogService.get_logs_by_order(query_db, order_id)
    return ResponseUtil.success(data=rows)
