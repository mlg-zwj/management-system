from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.collaboration_auth import CollaborationAuthDependency, CollaborationCurrentUserDependency
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel, ResultModel
from module_admin.entity.vo.production_preplan_order_vo import (
    GenerateProductionPreplanOrderModel,
    ProductionPreplanCandidateQueryModel,
    ProductionPreplanOrderDiscardModel,
    ProductionPreplanOrderModel,
    ProductionPreplanOrderPageQueryModel,
    ProductionPreplanSchedulingDecisionModel,
    ProductionPreplanOrderSyncModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.production_preplan_order_service import ProductionPreplanOrderService
from utils.log_util import logger
from utils.response_util import ResponseUtil


production_preplan_order_controller = APIRouterPro(
    prefix="/production/preplanOrder",
    order_num=30,
    tags=["生产管理-预排产工单"],
    dependencies=[PreAuthDependency()],
)

production_preplan_order_collaboration_controller = APIRouterPro(
    prefix="/production/preplanOrder",
    order_num=31,
    tags=["production-preplan-order-collaboration"],
    dependencies=[CollaborationAuthDependency()],
)


@production_preplan_order_controller.get(
    "/list",
    summary="获取预排产工单分页列表接口",
    response_model=PageResponseModel[ProductionPreplanOrderModel],
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:list")],
)
async def get_preplan_order_list(
    request: Request,
    query: Annotated[ProductionPreplanOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.get_preplan_order_list_services(query_db, query, is_page=True)
    logger.info("获取预排产工单列表成功")
    return ResponseUtil.success(model_content=result)


@production_preplan_order_controller.get(
    "/candidates",
    summary="获取可下达预排产工单候选零件接口",
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:list")],
)
async def get_preplan_order_candidates(
    request: Request,
    query: Annotated[ProductionPreplanCandidateQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.get_candidate_list_services(query_db, query)
    logger.info("获取预排产工单候选零件成功")
    return ResultModel.ok(result)


@production_preplan_order_controller.post(
    "/generate",
    summary="批量生成预排产工单接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:add")],
)
@Log(title="预排产工单", business_type=BusinessType.INSERT)
async def generate_preplan_order(
    request: Request,
    generate_model: GenerateProductionPreplanOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.generate_preplan_order_services(
        query_db,
        generate_model,
        current_user.user.user_id,
    )
    logger.info("批量生成预排产工单成功")
    return ResponseUtil.success(msg="生成成功", data=result)


@production_preplan_order_controller.post(
    "/sync/{preplan_order_id}",
    summary="同步预排产工单到排产系统接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:sync")],
)
@Log(title="预排产工单", business_type=BusinessType.UPDATE)
async def sync_preplan_order(
    request: Request,
    preplan_order_id: Annotated[int, Path(description="预排产工单ID")],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.sync_single_preplan_order_services(
        query_db,
        preplan_order_id,
        current_user.user.user_id,
    )
    logger.info("同步预排产工单成功")
    return ResponseUtil.success(msg=result.get("message", "同步完成"), data=result)


@production_preplan_order_controller.post(
    "/sync",
    summary="批量同步预排产工单到排产系统接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:sync")],
)
@Log(title="预排产工单", business_type=BusinessType.UPDATE)
async def sync_preplan_orders(
    request: Request,
    sync_model: ProductionPreplanOrderSyncModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.sync_preplan_order_services(
        query_db,
        sync_model,
        current_user.user.user_id,
    )
    logger.info("批量同步预排产工单成功")
    return ResponseUtil.success(msg=result.get("message", "同步完成"), data=result)


@production_preplan_order_collaboration_controller.post(
    "/decision/sync",
    summary="Sync scheduling preplan decision",
    response_model=ResponseBaseModel,
)
async def sync_preplan_scheduling_decision(
    request: Request,
    decision_model: ProductionPreplanSchedulingDecisionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CollaborationCurrentUserDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.sync_scheduling_decisions_services(
        query_db,
        decision_model,
        current_user.user.user_id,
    )
    logger.info("同步排产预排产决策成功")
    return ResponseUtil.success(msg=result.get("message", "同步完成"), data=result)


@production_preplan_order_controller.post(
    "/discard/{preplan_order_id}",
    summary="废弃预排产工单接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:discard")],
)
@Log(title="预排产工单", business_type=BusinessType.UPDATE)
async def discard_preplan_order(
    request: Request,
    preplan_order_id: Annotated[int, Path(description="预排产工单ID")],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    discard_model: ProductionPreplanOrderDiscardModel | None = None,
) -> Response:
    await ProductionPreplanOrderService.discard_preplan_order_services(
        query_db,
        preplan_order_id,
        discard_model,
        current_user.user.user_id,
    )
    logger.info("废弃预排产工单成功")
    return ResponseUtil.success(msg="废弃成功")


@production_preplan_order_controller.post(
    "/convert",
    summary="批量预排产工单转正式工单接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:convert")],
)
@Log(title="预排产工单", business_type=BusinessType.UPDATE)
async def convert_preplan_orders(
    request: Request,
    sync_model: ProductionPreplanOrderSyncModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.convert_preplan_orders_services(
        query_db,
        sync_model.ids,
        current_user.user.user_id,
    )
    logger.info("批量预排产工单转正式工单成功")
    return ResponseUtil.success(msg="转正式工单成功", data=result)


@production_preplan_order_controller.post(
    "/convert/{preplan_order_id}",
    summary="预排产工单转正式工单接口",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("production:preplanOrder:convert")],
)
@Log(title="预排产工单", business_type=BusinessType.UPDATE)
async def convert_preplan_order(
    request: Request,
    preplan_order_id: Annotated[int, Path(description="预排产工单ID")],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionPreplanOrderService.convert_preplan_order_services(query_db, preplan_order_id)
    logger.info("预排产工单转正式工单成功")
    return ResponseUtil.success(msg="转正式工单成功", data=result)
