"""
委外加工 — 工序字典与工艺路线 Controller
"""
from typing import Annotated, Optional

from fastapi import Query
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_entrust.service.process_service import ProcessService
from utils.response_util import ResponseUtil

process_controller = APIRouterPro(
    prefix='/entrust/process',
    order_num=9,
    tags=['委外管理-工序字典'],
    dependencies=[PreAuthDependency()],
)


@process_controller.get('/codes', summary='工序代码列表', response_model=DataResponseModel)
async def list_process_codes(query_db: Annotated[AsyncSession, DBSessionDependency()]):
    data = await ProcessService.list_codes(query_db)
    return ResponseUtil.success(data=data)


@process_controller.get('/routes', summary='常用工艺路线列表', response_model=DataResponseModel)
async def list_process_routes(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    keyword: Optional[str] = Query(None, description='路线关键字'),
    limit: int = Query(200, ge=1, le=500),
):
    data = await ProcessService.list_routes(query_db, keyword=keyword, limit=limit)
    return ResponseUtil.success(data=data)


@process_controller.get('/explain', summary='解析工艺路线字符串', response_model=DataResponseModel)
async def explain_route(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    route: str = Query(..., description='如 M-WC-QC'),
):
    data = await ProcessService.explain_route(query_db, route)
    return ResponseUtil.success(data=data)
