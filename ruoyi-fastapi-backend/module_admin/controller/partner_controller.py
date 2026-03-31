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
from module_admin.entity.vo.partner_vo import DeletePartnerModel, PartnerModel, PartnerPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.partner_service import PartnerService
from utils.log_util import logger
from utils.response_util import ResponseUtil

partner_controller = APIRouterPro(
    prefix='/system/partner',
    order_num=13,
    tags=['system-partner'],
    dependencies=[PreAuthDependency()],
)


@partner_controller.get(
    '/list',
    summary='Get partner list',
    description='Get partner list',
    response_model=PageResponseModel[PartnerModel],
    dependencies=[UserInterfaceAuthDependency('system:partner:list')],
)
async def get_system_partner_list(
    request: Request,
    partner_page_query: Annotated[PartnerPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    partner_page_query_result = await PartnerService.get_partner_list_services(
        query_db, partner_page_query, is_page=True
    )
    logger.info('get partner list success')
    return ResponseUtil.success(model_content=partner_page_query_result)


@partner_controller.post(
    '',
    summary='Add partner',
    description='Add partner',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:partner:add')],
)
@Log(title='Partner', business_type=BusinessType.INSERT)
async def add_system_partner(
    request: Request,
    add_partner: PartnerModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_partner.created_by = current_user.user.user_id
    add_partner.created_at = datetime.now()
    await PartnerService.add_partner_services(query_db, add_partner)
    logger.info('add partner success')
    return ResponseUtil.success(msg='add success')


@partner_controller.put(
    '',
    summary='Edit partner',
    description='Edit partner',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:partner:edit')],
)
@Log(title='Partner', business_type=BusinessType.UPDATE)
async def edit_system_partner(
    request: Request,
    edit_partner: PartnerModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_partner.updated_at = datetime.now()
    edit_partner.updated_by = current_user.user.user_id
    await PartnerService.edit_partner_services(query_db, edit_partner)
    logger.info('edit partner success')
    return ResponseUtil.success(msg='edit success')


@partner_controller.delete(
    '/{partner_ids}',
    summary='Delete partner',
    description='Delete partner',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:partner:remove')],
)
@Log(title='Partner', business_type=BusinessType.DELETE)
async def delete_system_partner(
    request: Request,
    partner_ids: Annotated[str, Path(description='partner ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_partner = DeletePartnerModel(ids=partner_ids)
    await PartnerService.delete_partner_services(query_db, delete_partner)
    logger.info('delete partner success')
    return ResponseUtil.success(msg='delete success')


@partner_controller.get(
    '/{partner_id}',
    summary='Get partner detail',
    description='Get partner detail',
    response_model=DynamicResponseModel[PartnerModel],
    dependencies=[UserInterfaceAuthDependency('system:partner:query')],
)
async def query_detail_system_partner(
    request: Request,
    partner_id: Annotated[int, Path(description='partner id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_partner_result = await PartnerService.get_partner_detail_services(query_db, partner_id)
    logger.info(f'get partner detail success, partner_id={partner_id}')
    partner_model = PartnerModel.model_validate(detail_partner_result) if detail_partner_result else None
    return ResponseUtil.success(model_content=partner_model)
