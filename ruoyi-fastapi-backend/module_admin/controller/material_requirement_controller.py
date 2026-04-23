from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, ResponseBaseModel
from module_admin.entity.vo.material_requirement_vo import (
    DeleteMaterialRequirementModel,
    MaterialRequirementCreateModel,
    MaterialRequirementEditModel,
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
    tags=['Admin - Material Requirement'],
    dependencies=[PreAuthDependency()],
)


@material_requirement_controller.get(
    '/list',
    summary='List material requirements',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_material_requirement_list(
    request: Request,
    query_object: Annotated[MaterialRequirementQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_services(query_db, query_object)
    logger.info('Listed material requirements')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.get(
    '/mold/{mold_id}',
    summary='List material requirements by mold',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def get_material_requirements_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='Mold ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_by_mold_id_services(query_db, mold_id)
    logger.info(f'Listed material requirements by mold: mold_id={mold_id}')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.get(
    '/part/{part_id}',
    summary='List material requirements by part',
    response_model=DataResponseModel[list[MaterialRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def get_material_requirements_by_part(
    request: Request,
    part_id: Annotated[int, Path(description='Part ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialRequirementService.get_requirement_list_by_part_id_services(query_db, part_id)
    logger.info(f'Listed material requirements by part: part_id={part_id}')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in rows])


@material_requirement_controller.get(
    '/{requirement_id}',
    summary='Get material requirement detail',
    response_model=DynamicResponseModel[MaterialRequirementModel],
    dependencies=[UserInterfaceAuthDependency('system:material:query')],
)
async def get_material_requirement_detail(
    request: Request,
    requirement_id: Annotated[int, Path(description='Requirement ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialRequirementService.get_requirement_detail_services(query_db, requirement_id)
    logger.info(f'Fetched material requirement detail: requirement_id={requirement_id}')
    return ResponseUtil.success(data=result.model_dump(by_alias=True) if result else None)


@material_requirement_controller.post(
    '',
    summary='Create material requirement',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:material:add')],
)
@Log(title='Material Requirement', business_type=BusinessType.INSERT)
async def add_material_requirement(
    request: Request,
    model: MaterialRequirementCreateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    await MaterialRequirementService.create_requirement_services(query_db, model)
    logger.info(f'Created material requirement: part_id={model.part_id}')
    return ResponseUtil.success(msg='新增成功')


@material_requirement_controller.put(
    '',
    summary='Update material requirement',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='Material Requirement', business_type=BusinessType.UPDATE)
async def update_material_requirement(
    request: Request,
    model: MaterialRequirementEditModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    await MaterialRequirementService.edit_requirement_services(query_db, model)
    logger.info(f'Updated material requirement: requirement_id={model.id}')
    return ResponseUtil.success(msg='修改成功')


@material_requirement_controller.delete(
    '/{ids}',
    summary='Delete material requirements',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:material:remove')],
)
@Log(title='Material Requirement', business_type=BusinessType.DELETE)
async def delete_material_requirement(
    request: Request,
    ids: str,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await MaterialRequirementService.delete_requirement_services(query_db, DeleteMaterialRequirementModel(ids=ids))
    logger.info(f'Deleted material requirements: ids={ids}')
    return ResponseUtil.success(msg='删除成功')


@material_requirement_controller.post(
    '/sync/mold/{mold_id}',
    summary='Sync shared material requirements by mold',
    response_model=DynamicResponseModel[MaterialRequirementSyncResultModel],
    dependencies=[UserInterfaceAuthDependency('system:mold:edit')],
)
@Log(title='Material Requirement', business_type=BusinessType.INSERT)
async def sync_material_requirements_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='Mold ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MaterialRequirementService.sync_shared_group_requirements_by_mold_services(
        query_db,
        mold_id,
        current_user.user.user_id,
    )
    logger.info(f'Synced material requirements by mold: mold_id={mold_id}')
    return ResponseUtil.success(data=result.model_dump(by_alias=True), msg='同步成功')
