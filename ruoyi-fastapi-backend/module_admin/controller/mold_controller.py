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
from module_admin.entity.vo.mold_vo import DeleteMoldModel, MoldAmountModel, MoldModel, MoldPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.mold_service import MoldService
from utils.log_util import logger
from utils.response_util import ResponseUtil

mold_controller = APIRouterPro(
    prefix='/system/mold', order_num=11, tags=['系统管理-模具管理'], dependencies=[PreAuthDependency()]
)


@mold_controller.get(
    '/list',
    summary='获取模具分页列表接口',
    response_model=PageResponseModel[MoldModel],
    dependencies=[UserInterfaceAuthDependency('system:mold:list')],
)
async def get_system_mold_list(
    request: Request,
    mold_page_query: Annotated[MoldPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    mold_page_query_result = await MoldService.get_mold_list_services(query_db, mold_page_query, is_page=True)
    logger.info('获取模具列表成功')
    return ResponseUtil.success(model_content=mold_page_query_result)


@mold_controller.post(
    '',
    summary='新增模具接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:add')],
)
@Log(title='模具管理', business_type=BusinessType.INSERT)
async def add_system_mold(
    request: Request,
    add_mold: MoldModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_mold.created_by = current_user.user.user_id
    add_mold.created_at = datetime.now()
    await MoldService.add_mold_services(query_db, add_mold)
    logger.info('新增模具成功')
    return ResponseUtil.success(msg='新增成功')


@mold_controller.post(
    '/import-zip',
    summary='模具ZIP批次导入接口',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:add')],
)
@Log(title='模具管理', business_type=BusinessType.IMPORT)
async def import_system_mold_zip(
    request: Request,
    file: UploadFile = File(..., description='ZIP文件'),
    project_id: Annotated[int | None, Form(description='关联项目ID')] = None,
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await MoldService.import_mold_zip_services(
            query_db,
            file,
            current_user.user.user_id,
            project_id=project_id,
        )
        logger.info(f'用户 {current_user.user.user_name} 导入模具 ZIP 成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入模具 ZIP 失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')


@mold_controller.put(
    '',
    summary='修改模具接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:edit')],
)
@Log(title='模具管理', business_type=BusinessType.UPDATE)
async def edit_system_mold(
    request: Request,
    edit_mold: MoldModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_mold.updated_by = current_user.user.user_id
    edit_mold.updated_at = datetime.now()
    await MoldService.edit_mold_services(query_db, edit_mold)
    logger.info('修改模具成功')
    return ResponseUtil.success(msg='修改成功')


@mold_controller.delete(
    '/{mold_ids}',
    summary='删除模具接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:remove')],
)
@Log(title='模具管理', business_type=BusinessType.DELETE)
async def delete_system_mold(
    request: Request,
    mold_ids: Annotated[str, Path(description='需要删除的模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await MoldService.delete_mold_services(query_db, DeleteMoldModel(ids=mold_ids))
    logger.info('删除模具成功')
    return ResponseUtil.success(msg='删除成功')


@mold_controller.get(
    '/{mold_id}',
    summary='获取模具详情接口',
    response_model=DynamicResponseModel[MoldModel],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def query_detail_system_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_mold_result = await MoldService.get_mold_detail_services(query_db, mold_id)
    mold_model = MoldModel.model_validate(detail_mold_result) if detail_mold_result else None
    logger.info(f'获取mold_id为{mold_id}的模具详情成功')
    return ResponseUtil.success(model_content=mold_model)


@mold_controller.get(
    '/amount/{mold_id}',
    summary='获取模具金额信息接口',
    response_model=DynamicResponseModel[MoldAmountModel],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def get_mold_amount(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    amount_result = await MoldService.get_mold_amount_services(query_db, mold_id)
    logger.info(f'获取mold_id为{mold_id}的模具金额成功')
    return ResponseUtil.success(model_content=amount_result)


@mold_controller.get(
    '/amount/list/mold/{mold_id}',
    summary='获取单个模具金额列表接口',
    response_model=DataResponseModel[list[MoldAmountModel]],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def get_mold_amount_list_by_mold_id(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    amount_list_result = await MoldService.get_mold_amount_list_by_mold_id_services(query_db, mold_id)
    logger.info(f'获取mold_id为{mold_id}的模具金额列表成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in amount_list_result])


@mold_controller.get(
    '/amount/list/{project_id}',
    summary='获取项目下模具金额列表接口',
    response_model=DataResponseModel[list[MoldAmountModel]],
    dependencies=[UserInterfaceAuthDependency('system:mold:query')],
)
async def get_mold_amount_list(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    amount_list_result = await MoldService.get_mold_amount_list_services(query_db, project_id)
    logger.info(f'获取project_id为{project_id}的模具金额列表成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in amount_list_result])


@mold_controller.post(
    '/amount',
    summary='新增模具金额接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:edit')],
)
@Log(title='模具金额', business_type=BusinessType.INSERT)
async def add_mold_amount(
    request: Request,
    add_amount: MoldAmountModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_amount.created_by = current_user.user.user_id
    add_amount.created_at = datetime.now()
    await MoldService.add_mold_amount_services(query_db, add_amount)
    logger.info('新增模具金额成功')
    return ResponseUtil.success(msg='新增成功')


@mold_controller.put(
    '/amount',
    summary='修改模具金额接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:edit')],
)
@Log(title='模具金额', business_type=BusinessType.UPDATE)
async def edit_mold_amount(
    request: Request,
    edit_amount: MoldAmountModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_amount.updated_by = current_user.user.user_id
    edit_amount.updated_at = datetime.now()
    await MoldService.edit_mold_amount_services(query_db, edit_amount)
    logger.info('修改模具金额成功')
    return ResponseUtil.success(msg='修改成功')


@mold_controller.delete(
    '/amount/{amount_id}',
    summary='删除模具金额接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:mold:remove')],
)
@Log(title='模具金额', business_type=BusinessType.DELETE)
async def delete_mold_amount(
    request: Request,
    amount_id: Annotated[int, Path(description='模具金额ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await MoldService.delete_mold_amount_services(query_db, amount_id)
    logger.info('删除模具金额成功')
    return ResponseUtil.success(msg='删除成功')
