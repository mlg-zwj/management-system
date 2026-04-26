from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from module_admin.entity.vo.material_mobile_vo import (
    MobileBatchOptionQueryModel,
    MobileMaterialInboundSaveModel,
    MobileMaterialOptionQueryModel,
    MobileMaterialOutboundSaveModel,
    MobileRecentRecordQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_mobile_service import MaterialMobileService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_mobile_controller = APIRouterPro(
    prefix='/material/mobile',
    order_num=24,
    tags=['warehouse-mobile-material-io'],
    dependencies=[PreAuthDependency()],
)


@material_mobile_controller.get(
    '/materials',
    summary='移动端物料选项列表接口',
    description='用于 uni-app 物料出入库页面搜索物料',
)
async def get_mobile_material_options(
    request: Request,
    query: Annotated[MobileMaterialOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialMobileService.get_material_options_services(query_db, query)
    logger.info('获取移动端物料选项列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/purchase-inbound-details',
    summary='移动端采购入库可选明细接口',
    description='按当前账号绑定供应商或指定供应商汇总可入库采购订单明细',
)
async def get_mobile_purchase_inbound_details(
    request: Request,
    query: Annotated[MobileMaterialOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await MaterialMobileService.get_purchase_inbound_detail_options_services(
        query_db,
        query,
        getattr(current_user.user, 'partner_id', None),
    )
    logger.info('获取移动端采购入库可选明细成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/warehouses',
    summary='移动端仓库选项列表接口',
    description='用于 uni-app 物料出入库页面选择仓库',
)
async def get_mobile_warehouse_options(
    request: Request,
    query: Annotated[MobileMaterialOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialMobileService.get_warehouse_options_services(query_db, query)
    logger.info('获取移动端仓库选项列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/partners',
    summary='移动端供应商选项列表接口',
    description='用于 uni-app 物料入库页面选择供应商',
)
async def get_mobile_partner_options(
    request: Request,
    query: Annotated[MobileMaterialOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await MaterialMobileService.get_partner_options_services(
        query_db,
        query,
        getattr(current_user.user, 'partner_id', None),
    )
    logger.info('获取移动端供应商选项列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/supplier-deliveries',
    summary='移动端供应商发货单列表接口',
    description='用于 uni-app 物料入库页面按供应商选择待入库发货单',
)
async def get_mobile_supplier_delivery_options(
    request: Request,
    query: Annotated[MobileMaterialOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await MaterialMobileService.get_supplier_delivery_options_services(
        query_db,
        query,
        getattr(current_user.user, 'partner_id', None),
    )
    logger.info('获取移动端供应商发货单列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/supplier-deliveries/{delivery_id}',
    summary='移动端供应商发货单明细接口',
    description='用于 uni-app 物料入库页面按发货单带出待入库明细',
)
async def get_mobile_supplier_delivery_detail(
    request: Request,
    delivery_id: Annotated[int, Path(description='supplier delivery id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    data = await MaterialMobileService.get_supplier_delivery_detail_services(
        query_db,
        delivery_id,
        getattr(current_user.user, 'partner_id', None),
    )
    logger.info('获取移动端供应商发货单明细成功')
    return ResponseUtil.success(data=data)


@material_mobile_controller.get(
    '/batches',
    summary='移动端出库批次选项列表接口',
    description='用于 uni-app 出库页面搜索可用批次',
)
async def get_mobile_batch_options(
    request: Request,
    query: Annotated[MobileBatchOptionQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialMobileService.get_batch_options_services(query_db, query)
    logger.info('获取移动端出库批次选项列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.get(
    '/inbound/list',
    summary='移动端最近入库单列表接口',
    description='用于 uni-app 查看最近提交的入库单',
)
async def get_mobile_inbound_list(
    request: Request,
    query: Annotated[MobileRecentRecordQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await MaterialMobileService.get_recent_inbound_list_services(
        query_db,
        query,
        getattr(current_user.user, 'partner_id', None),
    )
    logger.info('获取移动端最近入库单列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.post(
    '/inbound/save',
    summary='移动端提交入库单接口',
    description='用于 uni-app 提交手工物料入库单',
)
async def save_mobile_inbound(
    request: Request,
    payload: MobileMaterialInboundSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await MaterialMobileService.save_mobile_inbound_services(
            query_db,
            payload,
            current_user.user.user_id,
            current_user.user.nick_name or current_user.user.user_name,
            getattr(current_user.user, 'partner_id', None),
            getattr(current_user.user, 'partner_name', None),
        )
        logger.info('移动端提交入库单成功')
        return ResponseUtil.success(msg='入库单提交成功', dict_content=result)
    except Exception as exc:
        await query_db.rollback()
        logger.error(f'移动端提交入库单失败: {exc}')
        return ResponseUtil.error(msg=f'入库单提交失败: {str(exc)}')


@material_mobile_controller.get(
    '/outbound/list',
    summary='移动端最近出库单列表接口',
    description='用于 uni-app 查看最近提交的出库单',
)
async def get_mobile_outbound_list(
    request: Request,
    query: Annotated[MobileRecentRecordQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await MaterialMobileService.get_recent_outbound_list_services(query_db, query)
    logger.info('获取移动端最近出库单列表成功')
    return ResponseUtil.success(rows=rows)


@material_mobile_controller.post(
    '/outbound/save',
    summary='移动端提交出库单接口',
    description='用于 uni-app 提交物料出库单并扣减批次库存',
)
async def save_mobile_outbound(
    request: Request,
    payload: MobileMaterialOutboundSaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await MaterialMobileService.save_mobile_outbound_services(
            query_db,
            payload,
            current_user.user.user_id,
            current_user.user.nick_name or current_user.user.user_name,
        )
        logger.info('移动端提交出库单成功')
        return ResponseUtil.success(msg='出库单提交成功', dict_content=result)
    except Exception as exc:
        await query_db.rollback()
        logger.error(f'移动端提交出库单失败: {exc}')
        return ResponseUtil.error(msg=f'出库单提交失败: {str(exc)}')
