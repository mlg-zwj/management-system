"""生产进度控制器"""
from typing import Annotated, Optional
from fastapi import Query, Path
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from module_admin.entity.vo.user_vo import CurrentUserModel
from utils.response_util import ResponseUtil
from module_entrust.service.production_service import ProductionService
from module_entrust.entity.do.entrust_do import EntrustOutsourceOrder
from module_entrust.service.supplier_service import SupplierService


production_controller = APIRouterPro(
    prefix='/entrust/production',
    order_num=19,
    tags=['委外管理-生产进度'],
    dependencies=[PreAuthDependency()],
)


class ProgressReport(BaseModel):
    order_id: int = Field(..., description='工单ID')
    order_part_id: Optional[int] = Field(default=None, description='零件行ID')
    part_no: Optional[str] = Field(default=None, description='零件编号')
    status: str = Field(default='in_progress', description='状态: pending/in_progress/completed')
    progress_pct: int = Field(default=0, ge=0, le=100, description='进度百分比')
    remark: Optional[str] = Field(default=None, description='备注')


class BatchProgressReport(BaseModel):
    items: list[ProgressReport] = Field(min_length=1, description='批量上报项')


@production_controller.get('/list', summary='进度列表（按工单分组）')
async def get_progress_list(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Query(default=None, description='工单ID'),
):
    user_id = current_user.user.user_id
    sup = await SupplierService.resolve_supplier_for_user(
        query_db, user_id, current_user.user.partner_id
    )
    supplier_user_id = user_id if sup else None
    data = await ProductionService.get_progress_list(
        query_db, supplier_user_id=supplier_user_id, order_id=order_id,
    )
    return ResponseUtil.success(data=data)


@production_controller.get('/orders-for-select', summary='获取可选工单（已接单+生产中）')
async def get_orders_for_select(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    user_id = current_user.user.user_id
    sup = await SupplierService.resolve_supplier_for_user(
        query_db, user_id, current_user.user.partner_id
    )
    stmt = select(EntrustOutsourceOrder).where(
        EntrustOutsourceOrder.status == 'open',
        EntrustOutsourceOrder.stage.in_(['producing', 'shipping']),
    )
    if sup:
        stmt = stmt.where(EntrustOutsourceOrder.supplier_id == sup.id)
    stmt = stmt.order_by(EntrustOutsourceOrder.created_at.desc()).limit(100)
    orders = (await query_db.execute(stmt)).scalars().all()
    return ResponseUtil.success(data=[{'id': o.id, 'order_no': o.order_no} for o in orders])


@production_controller.get('/order/{order_id}/parts', summary='工单零件进度')
async def get_order_parts(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Path(...),
):
    data = await ProductionService.get_order_parts_for_report(query_db, order_id)
    return ResponseUtil.success(data=data)


@production_controller.post('/report', summary='上报单个零件进度')
async def report_progress(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    data: ProgressReport,
):
    try:
        record = await ProductionService.report_progress(
            query_db, data.model_dump(), current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data={
        'id': record.id, 'part_no': record.part_no,
        'status': record.status, 'progress_pct': record.progress_pct,
    }, msg='进度已更新')


@production_controller.post('/batch-report', summary='批量上报进度')
async def batch_report_progress(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    data: BatchProgressReport,
):
    # 按 order_id 分组处理
    order_groups: dict[int, list] = {}
    for item in data.items:
        oid = item.order_id
        if oid not in order_groups:
            order_groups[oid] = []
        order_groups[oid].append(item.model_dump())

    results = []
    for order_id, items in order_groups.items():
        batch = await ProductionService.batch_report_progress(
            query_db, order_id, items, current_user.user.user_id,
        )
        results.extend(batch)
    return ResponseUtil.success(data=results, msg='批量上报成功')
