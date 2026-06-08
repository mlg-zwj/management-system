from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel
from module_admin.entity.vo.material_stock_flow_vo import MaterialStockFlowModel, MaterialStockFlowPageQueryModel
from module_admin.service.material_stock_flow_service import MaterialStockFlowService
from utils.response_util import ResponseUtil


material_stock_flow_controller = APIRouterPro(
    prefix='/material/stock-flow',
    order_num=24,
    tags=['Warehouse Management - Material Stock Flow'],
    dependencies=[PreAuthDependency()],
)


@material_stock_flow_controller.get(
    '/list',
    response_model=PageResponseModel[MaterialStockFlowModel],
    summary='Get material stock flow list',
    dependencies=[UserInterfaceAuthDependency('material:batch:list')],
)
async def get_material_stock_flow_list(
    request: Request,
    query: Annotated[MaterialStockFlowPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialStockFlowService.get_list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)
