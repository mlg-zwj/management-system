from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from module_admin.entity.vo.procedure_work_report_vo import (
    ProcedureWorkReportListQueryModel,
    ProcedureWorkReportOrderQueryModel,
    ProcedureWorkReportSaveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procedure_work_report_service import ProcedureWorkReportService
from utils.log_util import logger
from utils.response_util import ResponseUtil

procedure_work_report_mobile_controller = APIRouterPro(
    prefix='/production/workReport/mobile',
    order_num=34,
    tags=['production-procedure-work-report-mobile'],
    dependencies=[PreAuthDependency()],
)


@procedure_work_report_mobile_controller.get('/list', summary='兼容旧移动端工序报工列表接口')
async def get_mobile_procedure_work_report_list(
    request: Request,
    query: Annotated[ProcedureWorkReportListQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProcedureWorkReportService.get_procedure_work_report_list_services(query_db, query)
    logger.info('获取兼容移动端工序报工记录列表成功')
    return ResponseUtil.success(rows=rows)


@procedure_work_report_mobile_controller.get('/orders', summary='兼容旧移动端工序报工订单候选接口')
async def get_mobile_procedure_work_report_orders(
    request: Request,
    query: Annotated[ProcedureWorkReportOrderQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await ProcedureWorkReportService.get_order_options_services(query_db, query.q, query.limit)
    logger.info('获取兼容移动端工序报工订单候选列表成功')
    return ResponseUtil.success(rows=rows)


@procedure_work_report_mobile_controller.post('/save', summary='兼容旧移动端工序报工保存接口')
async def save_mobile_procedure_work_report(
    request: Request,
    payload: ProcedureWorkReportSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await ProcedureWorkReportService.add_procedure_work_report_services(
            query_db,
            payload,
            current_user.user.user_id,
            current_user.user.nick_name or current_user.user.user_name,
        )
        logger.info('兼容移动端工序报工提交成功')
        return ResponseUtil.success(msg='报工成功', dict_content=result)
    except Exception as exc:
        await query_db.rollback()
        logger.error(f'兼容移动端工序报工提交失败: {exc}')
        return ResponseUtil.error(msg=f'报工失败: {str(exc)}')
