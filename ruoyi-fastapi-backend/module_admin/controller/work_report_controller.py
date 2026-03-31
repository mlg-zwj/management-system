from datetime import datetime
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel
from module_admin.entity.vo.work_report_vo import (
    WorkReportModel,
    WorkReportPageQueryModel,
    DeleteWorkReportModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.work_report_service import WorkReportService
from utils.log_util import logger
from utils.response_util import ResponseUtil

work_report_controller = APIRouterPro(
    prefix='/production/workReport', order_num=31, tags=['生产管理-工单报工'], dependencies=[PreAuthDependency()]
)


@work_report_controller.get(
    '/list',
    summary='获取报工记录分页列表接口',
    description='用于获取报工记录分页列表',
    response_model=PageResponseModel[WorkReportModel],
    dependencies=[UserInterfaceAuthDependency('production:workReport:list')],
)
async def get_work_report_list(
    request: Request,
    work_report_page_query: Annotated[WorkReportPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_report_page_query_result = await WorkReportService.get_work_report_list_services(
        query_db, work_report_page_query, is_page=True
    )
    logger.info('获取报工记录列表成功')
    return ResponseUtil.success(model_content=work_report_page_query_result)


@work_report_controller.post(
    '',
    summary='新增报工记录接口',
    description='用于新增报工记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workReport:add')],
)
@Log(title='工单报工', business_type=BusinessType.INSERT)
async def add_work_report(
    request: Request,
    add_work_report: WorkReportModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_work_report.created_by = current_user.user.user_id
    add_work_report.created_at = datetime.now()
    add_work_report.worker_id = current_user.user.user_id
    add_work_report.worker_name = current_user.user.nick_name
    await WorkReportService.add_work_report_services(query_db, add_work_report)
    logger.info('新增报工记录成功')
    return ResponseUtil.success(msg='报工成功')


@work_report_controller.delete(
    '/{work_report_ids}',
    summary='删除报工记录接口',
    description='用于删除报工记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workReport:remove')],
)
@Log(title='工单报工', business_type=BusinessType.DELETE)
async def delete_work_report(
    request: Request,
    work_report_ids: Annotated[str, Path(description='需要删除的报工记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_work_report = DeleteWorkReportModel(ids=work_report_ids)
    await WorkReportService.delete_work_report_services(query_db, delete_work_report)
    logger.info('删除报工记录成功')
    return ResponseUtil.success(msg='删除成功')


@work_report_controller.get(
    '/{work_report_id}',
    summary='获取报工记录详情接口',
    description='用于获取指定报工记录的详情信息',
    response_model=DynamicResponseModel[WorkReportModel],
    dependencies=[UserInterfaceAuthDependency('production:workReport:query')],
)
async def query_detail_work_report(
    request: Request,
    work_report_id: Annotated[int, Path(description='报工记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_report = await WorkReportService.get_work_report_detail_services(query_db, work_report_id)
    logger.info('获取报工记录详情成功')
    return ResponseUtil.success(data=work_report)
