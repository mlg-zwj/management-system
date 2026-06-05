"""异常上报控制器"""
from typing import Annotated
from fastapi import Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from datetime import date
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from module_admin.entity.vo.user_vo import CurrentUserModel
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel
from utils.response_util import ResponseUtil
from module_entrust.service.exception_service import ExceptionService
from module_entrust.entity.do.entrust_do import EntrustOutsourceOrder, EntrustOutsourceRequest
from module_entrust.service.supplier_service import SupplierService
from sqlalchemy import select


exception_controller = APIRouterPro(
    prefix='/entrust/exception',
    order_num=18,
    tags=['委外管理-异常上报'],
    dependencies=[PreAuthDependency()],
)


class ExceptionCreate(BaseModel):
    order_id: int = Field(..., description='关联工单ID')
    mold_code: str | None = Field(default=None, description='模具编号')
    part_no: str | None = Field(default=None, description='关联零件编号')
    description: str | None = Field(default=None, description='详细描述')
    reporter_name: str | None = Field(default=None, description='上报人')
    reporter_contact: str | None = Field(default=None, description='联系方式')
    images: list[str] = Field(default_factory=list, description='图片URL列表')
    is_delay: str = Field(default='no', description='是否延期: yes/no')
    new_deadline: date | None = Field(default=None, description='延期后的新交期')
    reporter_role: str = Field(default='processor', description='上报方角色')


@exception_controller.get('/orders-for-select', summary='获取可选工单列表')
async def get_orders_for_select(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    """获取当前用户可关联的工单列表（用于异常上报时选择工单）"""
    user_id = current_user.user.user_id
    # 判断角色：加工商看自己的工单，管理员看所有
    sup = await SupplierService.resolve_supplier_for_user(
        query_db, user_id, current_user.user.partner_id
    )
    stmt = select(EntrustOutsourceOrder).where(
        EntrustOutsourceOrder.status.notin_(['rejected', 'cancelled'])
    )
    if sup:
        stmt = stmt.where(EntrustOutsourceOrder.supplier_id == sup.id)
    stmt = stmt.order_by(EntrustOutsourceOrder.created_at.desc()).limit(100)
    orders = (await query_db.execute(stmt)).scalars().all()
    result = []
    for o in orders:
        item = {'id': o.id, 'order_no': o.order_no}
        # 查询关联询价单的 scope_json，提取模具号/零件号
        if o.request_id:
            req = (await query_db.execute(
                select(EntrustOutsourceRequest.scope_json).where(EntrustOutsourceRequest.id == o.request_id)
            )).scalar_one_or_none()
            if req:
                item['scope_json'] = req
        result.append(item)
    return ResponseUtil.success(data=result)


@exception_controller.get('/list', summary='异常列表', response_model=PageResponseModel)
async def list_exceptions(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Query(default=None),
    status: str = Query(default=None),
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    user_id = current_user.user.user_id
    sup = await SupplierService.resolve_supplier_for_user(
        query_db, user_id, current_user.user.partner_id
    )
    supplier_user_id = user_id if sup else None
    rows, total = await ExceptionService.list_exceptions(
        query_db, order_id=order_id, status=status,
        supplier_user_id=supplier_user_id,
        page_num=page_num, page_size=page_size,
    )
    result = []
    for r in rows:
        item = {
            'id': r.id, 'order_id': r.order_id, 'mold_code': r.mold_code,
            'part_no': r.part_no,
            'description': r.description,
            'reporter_name': r.reporter_name,
            'reporter_contact': r.reporter_contact,
            'images': r.images, 'new_deadline': str(r.new_deadline) if r.new_deadline else None,
            'is_delay': 'yes' if r.new_deadline else 'no',
            'reporter_role': r.reporter_role, 'status': r.status,
            'resolution': r.resolution,
            'created_at': r.created_at.isoformat() if r.created_at else None,
        }
        # 补充工单号
        order = (await query_db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == r.order_id)
        )).scalar_one_or_none()
        item['order_no'] = order.order_no if order else ''
        result.append(item)
    return ResponseUtil.success(rows=result, dict_content={'total': total})


@exception_controller.post('', summary='新建异常上报')
async def create_exception(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    data: ExceptionCreate,
):
    user_id = current_user.user.user_id
    exc = await ExceptionService.create_exception(query_db, data.model_dump(), user_id)
    return ResponseUtil.success(data={'id': exc.id})


@exception_controller.put('/{exception_id}/resolve', summary='处理异常')
async def resolve_exception(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    exception_id: int = Path(...),
    resolution: str = Query(..., description='处理结果'),
):
    user_id = current_user.user.user_id
    exc = await ExceptionService.resolve_exception(query_db, exception_id, resolution, user_id)
    return ResponseUtil.success(data={'id': exc.id, 'status': exc.status})
