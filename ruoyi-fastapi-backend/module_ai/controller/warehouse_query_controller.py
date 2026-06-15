from typing import Annotated

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.warehouse_query_vo import WarehouseAiQueryRequestModel
from module_ai.service.warehouse_query_service import WarehouseQueryService
from utils.response_util import ResponseUtil

warehouse_query_controller = APIRouterPro(
    prefix='/api/ai/warehouse',
    order_num=26,
    tags=['AI Management - Warehouse Query'],
    dependencies=[PreAuthDependency()],
)


@warehouse_query_controller.post(
    '/query',
    summary='Query current-user warehouse inventory records for AI conversation',
    description='Read-only warehouse list, mold list and inventory detail query endpoint for Agent.',
    response_model=DataResponseModel[dict],
)
async def query_warehouse_for_ai(
    request: Request,
    payload: WarehouseAiQueryRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await WarehouseQueryService.query_services(
        query_db,
        payload,
        current_user,
    )
    return ResponseUtil.success(data=result)
