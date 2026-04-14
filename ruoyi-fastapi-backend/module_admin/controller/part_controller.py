from datetime import datetime
from typing import Annotated

from fastapi import File, Form, Path, Query, Request, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.part_nc_requirement_vo import DeletePartNcRequirementModel, PartNcRequirementModel
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.part_nc_requirement_service import PartNcRequirementService
from module_admin.service.part_service import PartService
from utils.log_util import logger
from utils.response_util import ResponseUtil

part_controller = APIRouterPro(
    prefix='/system/part', order_num=12, tags=['系统管理-零件管理'], dependencies=[PreAuthDependency()]
)


@part_controller.get(
    '/list',
    summary='获取零件分页列表接口',
    description='用于获取零件分页列表',
    response_model=PageResponseModel[PartModel],
    dependencies=[UserInterfaceAuthDependency('system:part:list')],
)
async def get_system_part_list(
    request: Request,
    part_page_query: Annotated[PartPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartService.get_part_list_services(query_db, part_page_query, is_page=True)
    logger.info('获取零件列表成功')
    return ResponseUtil.success(model_content=result)


@part_controller.post(
    '',
    summary='新增零件接口',
    description='用于新增零件',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:add')],
)
@Log(title='零件管理', business_type=BusinessType.INSERT)
async def add_system_part(
    request: Request,
    add_part: PartModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_part.created_by = current_user.user.user_id
    add_part.created_at = datetime.now()
    await PartService.add_part_services(query_db, add_part)
    logger.info('新增零件成功')
    return ResponseUtil.success(msg='新增成功')


@part_controller.put(
    '',
    summary='修改零件接口',
    description='用于修改零件',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件管理', business_type=BusinessType.UPDATE)
async def edit_system_part(
    request: Request,
    edit_part: PartModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_part.updated_at = datetime.now()
    edit_part.updated_by = current_user.user.user_id
    await PartService.edit_part_services(query_db, edit_part)
    logger.info('修改零件成功')
    return ResponseUtil.success(msg='修改成功')


@part_controller.delete(
    '/{part_ids}',
    summary='删除零件接口',
    description='用于删除零件',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:remove')],
)
@Log(title='零件管理', business_type=BusinessType.DELETE)
async def delete_system_part(
    request: Request,
    part_ids: Annotated[str, Path(description='需要删除的零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_part = DeletePartModel(ids=part_ids)
    await PartService.delete_part_services(query_db, delete_part)
    logger.info('删除零件成功')
    return ResponseUtil.success(msg='删除成功')


@part_controller.get(
    '/{part_id}/ncRequirements',
    summary='获取零件程序单需求列表接口',
    description='用于获取指定零件的程序单需求列表',
    response_model=DataResponseModel[list[PartNcRequirementModel]],
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def get_part_nc_requirements(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartNcRequirementService.get_list_by_part_id_services(query_db, part_id)
    return ResponseUtil.success(data=result)


@part_controller.post(
    '/ncRequirement',
    summary='新增零件程序单需求接口',
    description='用于新增零件程序单需求',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件程序单需求', business_type=BusinessType.INSERT)
async def add_part_nc_requirement(
    request: Request,
    model: PartNcRequirementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await PartNcRequirementService.add_services(query_db, model)
    return ResponseUtil.success(msg='新增成功')


@part_controller.put(
    '/ncRequirement',
    summary='修改零件程序单需求接口',
    description='用于修改零件程序单需求',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件程序单需求', business_type=BusinessType.UPDATE)
async def edit_part_nc_requirement(
    request: Request,
    model: PartNcRequirementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_at = datetime.now()
    model.updated_by = current_user.user.user_id
    await PartNcRequirementService.edit_services(query_db, model)
    return ResponseUtil.success(msg='修改成功')


@part_controller.delete(
    '/ncRequirement/{ids}',
    summary='删除零件程序单需求接口',
    description='用于删除零件程序单需求',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件程序单需求', business_type=BusinessType.DELETE)
async def delete_part_nc_requirement(
    request: Request,
    ids: Annotated[str, Path(description='需求ID列表')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await PartNcRequirementService.delete_services(query_db, DeletePartNcRequirementModel(ids=ids))
    return ResponseUtil.success(msg='删除成功')


@part_controller.get(
    '/{part_id}',
    summary='获取零件详情接口',
    description='用于获取指定零件的详情信息',
    response_model=DynamicResponseModel[PartModel],
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def query_detail_system_part(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_part_result = await PartService.get_part_detail_services(query_db, part_id)
    logger.info(f'获取 part_id={part_id} 的信息成功')
    part_model = PartModel.model_validate(detail_part_result) if detail_part_result else None
    return ResponseUtil.success(model_content=part_model)


@part_controller.post(
    '/import',
    summary='导入零件 Excel 接口',
    description='用于导入零件报价单 Excel 数据',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:add')],
)
@Log(title='零件管理', business_type=BusinessType.IMPORT)
async def import_system_part_excel(
    request: Request,
    mold_id: Annotated[int, Form(description='关联模具ID')],
    file: UploadFile = File(..., description='Excel文件'),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await PartService.import_part_excel_services(query_db, file, mold_id, current_user.user.user_id)
        logger.info(f'用户 {current_user.user.user_name} 导入零件 Excel 成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入零件 Excel 失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')
