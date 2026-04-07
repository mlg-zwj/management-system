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
from module_admin.entity.vo.trial_mold_vo import (
    DeleteDeliveryModel,
    DeleteTrialMoldModel,
    DeliveryModel,
    DeliveryPageQueryModel,
    TrialMoldCompleteModel,
    TrialMoldModel,
    TrialMoldPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.trial_mold_service import DeliveryService, TrialMoldService
from utils.log_util import logger
from utils.response_util import ResponseUtil

trial_mold_controller = APIRouterPro(
    prefix='/trialMold', order_num=26, tags=['交付管理-试模记录'], dependencies=[PreAuthDependency()]
)

delivery_controller = APIRouterPro(
    prefix='/delivery', order_num=27, tags=['交付管理-交付记录'], dependencies=[PreAuthDependency()]
)


@trial_mold_controller.get(
    '/list',
    summary='获取试模记录分页列表接口',
    description='用于获取试模记录分页列表',
    response_model=PageResponseModel[TrialMoldModel],
    dependencies=[UserInterfaceAuthDependency('trial:mold:list')],
)
async def get_trial_mold_list(
    request: Request,
    query_object: Annotated[TrialMoldPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await TrialMoldService.get_trial_mold_list_services(query_db, query_object, is_page=True)
    logger.info('获取试模记录列表成功')
    return ResponseUtil.success(model_content=result)


@trial_mold_controller.get(
    '/{trial_id}',
    summary='获取试模记录详情接口',
    description='用于获取指定试模记录的详情信息',
    response_model=DynamicResponseModel[TrialMoldModel],
    dependencies=[UserInterfaceAuthDependency('trial:mold:query')],
)
async def query_trial_mold_detail(
    request: Request,
    trial_id: Annotated[int, Path(description='试模记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    trial = await TrialMoldService.get_trial_mold_detail_services(query_db, trial_id)
    logger.info('获取试模记录详情成功')
    return ResponseUtil.success(data=trial)


@trial_mold_controller.post(
    '',
    summary='新增试模记录接口',
    description='用于新增试模记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('trial:mold:add')],
)
@Log(title='试模记录', business_type=BusinessType.INSERT)
async def add_trial_mold(
    request: Request,
    trial: TrialMoldModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await TrialMoldService.add_trial_mold_services(
        query_db, trial, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('新增试模记录成功')
    return ResponseUtil.success(msg='新增成功')


@trial_mold_controller.put(
    '',
    summary='修改试模记录接口',
    description='用于修改试模记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('trial:mold:edit')],
)
@Log(title='试模记录', business_type=BusinessType.UPDATE)
async def edit_trial_mold(
    request: Request,
    trial: TrialMoldModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await TrialMoldService.edit_trial_mold_services(query_db, trial, current_user.user.user_id)
    logger.info('修改试模记录成功')
    return ResponseUtil.success(msg='修改成功')


@trial_mold_controller.put(
    '/{trial_id}/start',
    summary='开始试模接口',
    description='用于开始试模',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('trial:mold:execute')],
)
@Log(title='试模记录', business_type=BusinessType.UPDATE)
async def start_trial(
    request: Request,
    trial_id: Annotated[int, Path(description='试模记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await TrialMoldService.start_trial_services(query_db, trial_id, current_user.user.user_id, current_user.user.nick_name)
    logger.info('开始试模成功')
    return ResponseUtil.success(msg='操作成功')


@trial_mold_controller.put(
    '/{trial_id}/complete',
    summary='完成试模接口',
    description='用于完成试模并区分成功/失败分支',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('trial:mold:execute')],
)
@Log(title='试模记录', business_type=BusinessType.UPDATE)
async def complete_trial(
    request: Request,
    trial_id: Annotated[int, Path(description='试模记录ID')],
    payload: TrialMoldCompleteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await TrialMoldService.complete_trial_services(
        query_db, trial_id, payload, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('完成试模成功')
    return ResponseUtil.success(msg='操作成功', data=result)


@trial_mold_controller.delete(
    '/{trial_ids}',
    summary='删除试模记录接口',
    description='用于删除试模记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('trial:mold:remove')],
)
@Log(title='试模记录', business_type=BusinessType.DELETE)
async def delete_trial_mold(
    request: Request,
    trial_ids: Annotated[str, Path(description='需要删除的试模记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_trial = DeleteTrialMoldModel(ids=trial_ids)
    await TrialMoldService.delete_trial_mold_services(query_db, delete_trial)
    logger.info('删除试模记录成功')
    return ResponseUtil.success(msg='删除成功')


@delivery_controller.get(
    '/list',
    summary='获取交付记录分页列表接口',
    description='用于获取交付记录分页列表',
    response_model=PageResponseModel[DeliveryModel],
    dependencies=[UserInterfaceAuthDependency('delivery:list')],
)
async def get_delivery_list(
    request: Request,
    query_object: Annotated[DeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await DeliveryService.get_delivery_list_services(query_db, query_object, is_page=True)
    logger.info('获取交付记录列表成功')
    return ResponseUtil.success(model_content=result)


@delivery_controller.get(
    '/{delivery_id}',
    summary='获取交付记录详情接口',
    description='用于获取指定交付记录的详情信息',
    response_model=DynamicResponseModel[DeliveryModel],
    dependencies=[UserInterfaceAuthDependency('delivery:query')],
)
async def query_delivery_detail(
    request: Request,
    delivery_id: Annotated[int, Path(description='交付记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delivery = await DeliveryService.get_delivery_detail_services(query_db, delivery_id)
    logger.info('获取交付记录详情成功')
    return ResponseUtil.success(data=delivery)


@delivery_controller.post(
    '',
    summary='新增交付记录接口',
    description='用于新增交付记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('delivery:add')],
)
@Log(title='交付记录', business_type=BusinessType.INSERT)
async def add_delivery(
    request: Request,
    delivery: DeliveryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DeliveryService.add_delivery_services(
        query_db, delivery, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('新增交付记录成功')
    return ResponseUtil.success(msg='新增成功')


@delivery_controller.put(
    '',
    summary='修改交付记录接口',
    description='用于修改交付记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('delivery:edit')],
)
@Log(title='交付记录', business_type=BusinessType.UPDATE)
async def edit_delivery(
    request: Request,
    delivery: DeliveryModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DeliveryService.edit_delivery_services(query_db, delivery, current_user.user.user_id)
    logger.info('修改交付记录成功')
    return ResponseUtil.success(msg='修改成功')


@delivery_controller.put(
    '/{delivery_id}/deliver',
    summary='发货接口',
    description='用于发货',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('delivery:execute')],
)
@Log(title='交付记录', business_type=BusinessType.UPDATE)
async def deliver(
    request: Request,
    delivery_id: Annotated[int, Path(description='交付记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DeliveryService.deliver_services(query_db, delivery_id, current_user.user.user_id, current_user.user.nick_name)
    logger.info('发货成功')
    return ResponseUtil.success(msg='操作成功')


@delivery_controller.put(
    '/{delivery_id}/receive',
    summary='签收接口',
    description='用于签收',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('delivery:execute')],
)
@Log(title='交付记录', business_type=BusinessType.UPDATE)
async def receive(
    request: Request,
    delivery_id: Annotated[int, Path(description='交付记录ID')],
    acceptance_result: int,
    acceptance_remark: str = '',
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
) -> Response:
    await DeliveryService.receive_services(query_db, delivery_id, acceptance_result, acceptance_remark)
    logger.info('签收成功')
    return ResponseUtil.success(msg='操作成功')


@delivery_controller.delete(
    '/{delivery_ids}',
    summary='删除交付记录接口',
    description='用于删除交付记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('delivery:remove')],
)
@Log(title='交付记录', business_type=BusinessType.DELETE)
async def delete_delivery(
    request: Request,
    delivery_ids: Annotated[str, Path(description='需要删除的交付记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_delivery = DeleteDeliveryModel(ids=delivery_ids)
    await DeliveryService.delete_delivery_services(query_db, delete_delivery)
    logger.info('删除交付记录成功')
    return ResponseUtil.success(msg='删除成功')
