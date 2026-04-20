from typing import Annotated

from fastapi import Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procedure_work_report_service import ProcedureWorkReportService
from utils.response_util import ResponseUtil

scheduling_dashboard_controller = APIRouterPro(
    prefix='/scheduling/api',
    order_num=34,
    tags=['scheduling-dashboard'],
    dependencies=[PreAuthDependency()],
)


class DashboardOrderActionModel(BaseModel):
    reference: str = Field(description='order reference')
    action: str = Field(description='start/sendback/finish/cancel/pause')
    remark: str | None = Field(default=None, description='optional remark')


class DashboardOutsourceModel(BaseModel):
    reference: str = Field(description='order reference')
    reason: str | None = Field(default=None, description='optional reason')
    confirm: bool | None = Field(default=None, description='reserved')
    create_outsource_order: bool | None = Field(default=None, description='reserved')
    supplier_id: int | None = Field(default=None, description='reserved')
    supplier_name: str | None = Field(default=None, description='reserved')
    process: str | None = Field(default=None, description='reserved')
    part_code: str | None = Field(default=None, description='reserved')
    mold_code: str | None = Field(default=None, description='reserved')
    project_code: str | None = Field(default=None, description='reserved')


@scheduling_dashboard_controller.get(
    '/dashboard/orders/',
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:list')],
)
async def get_dashboard_orders(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    filter: Annotated[str | None, Query(alias='filter')] = 'all',
    page: Annotated[int | None, Query(alias='page')] = 1,
    page_size: Annotated[int | None, Query(alias='page_size')] = 20,
    q: Annotated[str | None, Query(alias='q')] = None,
    search: Annotated[str | None, Query(alias='search')] = None,
) -> Response:
    query_text = q if q is not None else search
    result = await ProcedureWorkReportService.get_dashboard_orders_services(
        query_db,
        query_text=query_text,
        filter_value=filter,
        page=page or 1,
        page_size=page_size or 20,
    )
    return ResponseUtil.success(dict_content=result)


@scheduling_dashboard_controller.post(
    '/dashboard/order-action/',
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:add')],
)
async def run_dashboard_order_action(
    request: Request,
    payload: DashboardOrderActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    operator_name = current_user.user.nick_name or current_user.user.user_name
    result = await ProcedureWorkReportService.run_dashboard_order_action_services(
        query_db,
        reference=payload.reference,
        action=payload.action,
        user_id=current_user.user.user_id,
        operator_name=operator_name,
        remark=payload.remark,
    )
    return ResponseUtil.success(msg=result.get('message') or 'success', dict_content=result)


@scheduling_dashboard_controller.post(
    '/machine-schedule/outsource/',
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:add')],
)
async def run_dashboard_outsource(
    request: Request,
    payload: DashboardOutsourceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    operator_name = current_user.user.nick_name or current_user.user.user_name
    result = await ProcedureWorkReportService.run_dashboard_outsource_services(
        query_db,
        reference=payload.reference,
        user_id=current_user.user.user_id,
        operator_name=operator_name,
        reason=payload.reason,
    )
    return ResponseUtil.success(msg=result.get('message') or 'success', dict_content=result)
