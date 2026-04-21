from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel
from module_admin.entity.vo.material_requirement_vo import (
    MaterialRequirementModel,
    MaterialRequirementQueryModel,
    MaterialRequirementSyncResultModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_requirement_service import MaterialRequirementService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_requirement_controller = APIRouterPro(
    prefix='/system/materialRequirement',
    order_num=12,
    tags=['系统管理-物料需求管理'],
    dependencies=[PreAuthDependency()],
)


@material_requirement_controller.get(
    '/list',
    summary='查询物料需求列表',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_material_requirement_list(
    request: Request,
    query_object: Annotated[MaterialRequirementQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_services(query_db, query_object)
    logger.info('查询物料需求列表成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.get(
    '/mold/{mold_id}',
    summary='查询模具下的物料需求',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def get_material_requirements_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_by_mold_id_services(query_db, mold_id)
    logger.info(f'查询模具物料需求成功 mold_id={mold_id}')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.get(
    '/part/{part_id}',
    summary='查询零件关联的物料需求',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def get_material_requirements_by_part(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_by_part_id_services(query_db, part_id)
    logger.info(f'查询零件物料需求成功 part_id={part_id}')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.post(
    '/sync/mold/{mold_id}',
    summary='手动同步模具共料需求',
    response_model=DynamicResponseModel[MaterialRequirementSyncResultModel],
    dependencies=[UserInterfaceAuthDependency('system:mold:edit')],
)
@Log(title='物料需求管理', business_type=BusinessType.INSERT)
async def sync_material_requirements_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MaterialRequirementService.sync_shared_group_requirements_by_mold_services(
        query_db,
        mold_id,
        current_user.user.user_id,
    )
    logger.info(f'同步模具共料需求成功 mold_id={mold_id}')
    return ResponseUtil.success(data=result.model_dump(by_alias=True), msg='同步成功')
