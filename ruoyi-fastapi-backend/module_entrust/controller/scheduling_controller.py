"""
排产直推 — 接收推送、查询批次、决策创建项目
"""
from typing import Annotated, Optional

from fastapi import Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.entity.vo.entrust_vo import (
    SchedulingBatchQuery,
    SchedulingDecideRequest,
    SchedulingLineItem,
)
from module_entrust.service.scheduling_service import SchedulingService
from utils.response_util import ResponseUtil

# 无需认证的公开接口（供排产系统推送数据）
scheduling_public_controller = APIRouterPro(
    prefix='/entrust/scheduling',
    order_num=19,
    tags=['委外管理-排产直推'],
)


@scheduling_public_controller.post(
    '/import',
    summary='接收排产推送数据（单条）',
    response_model=DataResponseModel,
)
async def import_scheduling_data(
    db: Annotated[AsyncSession, DBSessionDependency()],
    item: SchedulingLineItem,
):
    """
    接收 mold-scheduling 推送的委外数据（单条扁平 JSON），幂等写入。
    每次 POST = 一个委外单（batch_no 取 callbackRef）。
    无需登录认证。
    """
    # 用 callbackRef 作为批次号，每次推送生成一个独立委外单
    batch_no = item.callback_ref
    outsource_type = item.outsource_scope or 'operation'
    source_system = item.source_system or 'mold-scheduling'
    # model_dump(by_alias=True) 保留原始 camelCase 键名 + extra 字段
    lines_data = [item.model_dump(by_alias=True)]
    result = await SchedulingService.import_scheduling_data(
        db=db,
        batch_no=batch_no,
        outsource_type=outsource_type,
        source_system=source_system,
        lines_data=lines_data,
        remark=item.remark,
    )
    return ResponseUtil.success(data=result)


# 需要认证的内部接口
scheduling_controller = APIRouterPro(
    prefix='/entrust/scheduling',
    order_num=20,
    tags=['委外管理-排产直推'],
)


@scheduling_controller.get(
    '/batches',
    summary='查询排产推送批次列表',
    response_model=PageResponseModel,
)
async def list_scheduling_batches(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    status: Optional[str] = Query(default=None),
    batch_no: Optional[str] = Query(default=None),
):
    """查询排产推送的批次列表（分页、按状态筛选）"""
    result = await SchedulingService.list_batches(
        db=db,
        page_num=page_num,
        page_size=page_size,
        status=status,
        batch_no=batch_no,
    )
    return ResponseUtil.success(
        rows=result.get('rows', []),
        dict_content={'total': result.get('total', 0)},
    )


@scheduling_controller.get(
    '/batch/{batch_id}/lines',
    summary='查询批次明细行',
    response_model=DataResponseModel,
)
async def get_scheduling_lines(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    batch_id: int = Path(..., description='批次ID'),
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
):
    """查询指定批次下的所有明细行"""
    result = await SchedulingService.list_lines(
        db=db,
        batch_id=batch_id,
        page_num=page_num,
        page_size=page_size,
    )
    return ResponseUtil.success(data=result)


@scheduling_controller.post(
    '/batch/{batch_id}/decide',
    summary='决策：将排产推送数据创建为委外项目',
    response_model=DataResponseModel,
)
async def decide_scheduling_batch(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    batch_id: int = Path(..., description='批次ID'),
    req: SchedulingDecideRequest = None,
):
    """决策：将排产推送的批次数据转换为项目，复用现有创建项目流水线"""
    title = req.title if req else None
    user_id = current_user.user.user_id if current_user and current_user.user else None
    result = await SchedulingService.decide_batch(
        db=db,
        batch_id=batch_id,
        user_id=user_id,
        title=title,
    )
    return ResponseUtil.success(data=result)
