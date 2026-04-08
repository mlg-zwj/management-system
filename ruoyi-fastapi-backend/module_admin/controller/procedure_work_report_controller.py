from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, ResponseBaseModel
from module_admin.entity.vo.procedure_work_report_vo import (
    DeleteProcedureWorkReportModel,
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportModel,
    ProcedureWorkReportOrderQueryModel,
    ProcedureWorkReportSaveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procedure_work_report_service import ProcedureWorkReportService
from utils.log_util import logger
from utils.response_util import ResponseUtil

procedure_work_report_controller = APIRouterPro(
    prefix='/production/procedureWorkReport',
    order_num=33,
    tags=['生产管理-工序报工'],
    dependencies=[PreAuthDependency()],
)


@procedure_work_report_controller.get(
    '/list',
    summary='获取工序报工列表接口',
    description='用于获取工序报工记录列表',
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:list')],
)
async def get_procedure_work_report_list(
    request: Request,
    query: Annotated[ProcedureWorkReportListQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProcedureWorkReportService.get_procedure_work_report_list_services(query_db, query)
    logger.info('获取工序报工记录列表成功')
    return ResponseUtil.success(rows=rows)


@procedure_work_report_controller.get(
    '/orders',
    summary='获取工序报工订单候选列表接口',
    description='用于搜索工序报工关联的生产订单',
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:list')],
)
async def get_procedure_work_report_orders(
    request: Request,
    query: Annotated[ProcedureWorkReportOrderQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProcedureWorkReportService.get_order_options_services(query_db, query.q, query.limit)
    logger.info('获取工序报工订单候选列表成功')
    return ResponseUtil.success(rows=rows)


@procedure_work_report_controller.get(
    '/{report_id}',
    summary='获取工序报工详情接口',
    description='用于获取指定工序报工记录详情',
    response_model=DynamicResponseModel[ProcedureWorkReportModel],
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:query')],
)
async def get_procedure_work_report_detail(
    request: Request,
    report_id: Annotated[int, Path(description='工序报工记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    data = await ProcedureWorkReportService.get_procedure_work_report_detail_services(query_db, report_id)
    logger.info('获取工序报工记录详情成功')
    return ResponseUtil.success(data=data)


@procedure_work_report_controller.post(
    '',
    summary='新增工序报工接口',
    description='用于提交工序报工记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:add')],
)
@Log(title='工序报工', business_type=BusinessType.INSERT)
async def add_procedure_work_report(
    request: Request,
    payload: ProcedureWorkReportSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcedureWorkReportService.add_procedure_work_report_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('新增工序报工记录成功')
    return ResponseUtil.success(msg='报工成功', dict_content=result)


@procedure_work_report_controller.delete(
    '/{report_ids}',
    summary='删除工序报工接口',
    description='用于删除工序报工记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:procedureWorkReport:remove')],
)
@Log(title='工序报工', business_type=BusinessType.DELETE)
async def delete_procedure_work_report(
    request: Request,
    report_ids: Annotated[str, Path(description='需要删除的工序报工记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_model = DeleteProcedureWorkReportModel(ids=report_ids)
    await ProcedureWorkReportService.delete_procedure_work_report_services(query_db, delete_model)
    logger.info('删除工序报工记录成功')
    return ResponseUtil.success(msg='删除成功')
