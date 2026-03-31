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
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.unit_vo import DeleteUnitModel, UnitModel, UnitPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.unit_service import UnitService
from utils.log_util import logger
from utils.response_util import ResponseUtil

unit_controller = APIRouterPro(
    prefix='/system/unit',
    order_num=13,
    tags=['往来单位管理'],
    dependencies=[PreAuthDependency()],
)


@unit_controller.get(
    '/list',
    summary='获取往来单位列表',
    description='获取往来单位列表',
    response_model=PageResponseModel[UnitModel],
    dependencies=[UserInterfaceAuthDependency('system:unit:list')],
)
async def get_system_unit_list(
    request: Request,
    unit_page_query: Annotated[UnitPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    unit_page_query_result = await UnitService.get_unit_list_services(
        query_db, unit_page_query, is_page=True
    )
    logger.info('获取单位列表成功')
    return ResponseUtil.success(model_content=unit_page_query_result)


@unit_controller.post(
    '',
    summary='新增往来单位',
    description='新增往来单位',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:unit:add')],
)
@Log(title='往来单位', business_type=BusinessType.INSERT)
async def add_system_unit(
    request: Request,
    add_unit: UnitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_unit.created_by = current_user.user.user_id
    add_unit.created_at = datetime.now()
    await UnitService.add_unit_services(query_db, add_unit)
    logger.info('新增单位成功')
    return ResponseUtil.success(msg='新增成功')


@unit_controller.put(
    '',
    summary='修改往来单位',
    description='修改往来单位',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:unit:edit')],
)
@Log(title='往来单位', business_type=BusinessType.UPDATE)
async def edit_system_unit(
    request: Request,
    edit_unit: UnitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_unit.updated_at = datetime.now()
    edit_unit.updated_by = current_user.user.user_id
    await UnitService.edit_unit_services(query_db, edit_unit)
    logger.info('编辑单位成功')
    return ResponseUtil.success(msg='修改成功')


@unit_controller.delete(
    '/{unit_ids}',
    summary='删除往来单位',
    description='删除往来单位',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:unit:remove')],
)
@Log(title='往来单位', business_type=BusinessType.DELETE)
async def delete_system_unit(
    request: Request,
    unit_ids: Annotated[str, Path(description='单位ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_unit = DeleteUnitModel(ids=unit_ids)
    await UnitService.delete_unit_services(query_db, delete_unit)
    logger.info('删除单位成功')
    return ResponseUtil.success(msg='删除成功')


@unit_controller.get(
    '/{unit_id}',
    summary='获取往来单位详情',
    description='获取往来单位详情',
    response_model=DynamicResponseModel[UnitModel],
    dependencies=[UserInterfaceAuthDependency('system:unit:query')],
)
async def query_detail_system_unit(
    request: Request,
    unit_id: Annotated[int, Path(description='单位ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_unit_result = await UnitService.get_unit_detail_services(query_db, unit_id)
    logger.info(f'获取单位详情成功, unit_id={unit_id}')
    unit_model = UnitModel.model_validate(detail_unit_result) if detail_unit_result else None
    return ResponseUtil.success(model_content=unit_model)
