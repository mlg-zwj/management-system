from typing import Annotated

from fastapi import Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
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
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reference: str = Field(description='order reference')
    action: str = Field(description='start/sendback/finish/quality/cancel/pause')
    remark: str | None = Field(default=None, description='optional remark')
    face_detail: str | None = Field(default=None, description='face detail')
    resource: str | None = Field(default=None, description='resource code')
    operator: str | None = Field(default=None, description='operator')
    actual_quantity: float | None = Field(default=None, description='actual completed quantity')
    qualified_quantity: float | None = Field(default=None, description='qualified quantity')
    rework_quantity: float | None = Field(default=None, description='rework quantity')
    scrap_quantity: float | None = Field(default=None, description='scrap quantity')
    quality_result: str | None = Field(default=None, description='quality result')
    quality_disposition: str | None = Field(default=None, description='quality disposition')
    quality_reason: str | None = Field(default=None, description='quality reason')


class DashboardOutsourceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    reference: str = Field(description='order reference')
    reason: str | None = Field(default=None, description='optional reason')
    face_detail: str | None = Field(default=None, description='face detail')
    resource: str | None = Field(default=None, description='resource code')
    operator: str | None = Field(default=None, description='operator')
    confirm: bool | None = Field(default=None, description='reserved')
    create_outsource_order: bool | None = Field(default=None, description='reserved')
    outsource_scope: str | None = Field(default=None, description='part/operation')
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
        face_detail=payload.face_detail,
        resource=payload.resource,
        operator=payload.operator,
        actual_quantity=payload.actual_quantity,
        qualified_quantity=payload.qualified_quantity,
        rework_quantity=payload.rework_quantity,
        scrap_quantity=payload.scrap_quantity,
        quality_result=payload.quality_result,
        quality_disposition=payload.quality_disposition,
        quality_reason=payload.quality_reason,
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
        face_detail=payload.face_detail,
        resource=payload.resource,
        operator=payload.operator,
        create_outsource_order=payload.create_outsource_order,
        outsource_scope=payload.outsource_scope,
        supplier_id=payload.supplier_id,
        supplier_name=payload.supplier_name,
    )
    return ResponseUtil.success(msg=result.get('message') or 'success', dict_content=result)
