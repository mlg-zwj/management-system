from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.app_version_release_vo import AppVersionCheckQueryModel, AppVersionCheckResultModel
from module_admin.service.app_version_release_service import AppVersionReleaseService
from utils.log_util import logger
from utils.response_util import ResponseUtil

app_version_release_controller = APIRouterPro(prefix='/app/version', order_num=2, tags=['app-version'])


@app_version_release_controller.get(
    '/check',
    summary='移动端检查更新接口',
    description='用于 Android / iOS 客户端检查是否存在已发布的新版本',
    response_model=DataResponseModel[AppVersionCheckResultModel],
)
async def check_app_version(
    request: Request,
    query: Annotated[AppVersionCheckQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await AppVersionReleaseService.check_version_services(query_db, query)
    logger.info(f'移动端检查更新成功: {query.app_code}/{query.platform}/{query.current_version_code}')
    return ResponseUtil.success(data=result)
