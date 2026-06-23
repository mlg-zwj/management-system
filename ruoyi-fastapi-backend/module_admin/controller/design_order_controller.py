from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel
from exceptions.exception import PermissionException
from module_admin.entity.vo.design_order_vo import (
    DesignOrderDetailModel,
    DesignOrderItemDetailModel,
    DesignOrderItemScrapDecisionModel,
    DesignOrderItemUpdateModel,
    DesignOrderModel,
    DesignOrderPageQueryModel,
    DesignOrderRejectModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.design_order_service import DesignOrderService
from utils.log_util import logger
from utils.response_util import ResponseUtil

design_order_controller = APIRouterPro(
    prefix="/design/order",
    order_num=22,
    tags=["设计管理-设计订单"],
    dependencies=[PreAuthDependency()],
)

DESIGN_ORDER_APPROVE_PERMISSIONS = {"*:*:*", "design:order:approve", "design:order:edit"}
DESIGN_ORDER_APPROVE_ROLE_KEYS = {
    "admin",
    "design_manager",
}


def _is_design_manager_user(current_user: CurrentUserModel) -> bool:
    roles = set(current_user.roles or [])
    if roles & DESIGN_ORDER_APPROVE_ROLE_KEYS:
        return True
    for role in list(getattr(current_user.user, "role", []) or []):
        role_key = str(getattr(role, "role_key", "") or "").strip()
        if role_key in DESIGN_ORDER_APPROVE_ROLE_KEYS:
            return True
    return False


def _is_design_order_admin_override(current_user: CurrentUserModel) -> bool:
    if not current_user:
        return False
    permissions = set(current_user.permissions or [])
    if "*:*:*" in permissions:
        return True
    roles = set(current_user.roles or [])
    if "admin" in roles:
        return True
    for role in list(getattr(current_user.user, "role", []) or []):
        role_key = str(getattr(role, "role_key", "") or "").strip()
        if role_key == "admin":
            return True
    return False


def _ensure_design_order_approve_auth(current_user: CurrentUserModel) -> None:
    permissions = set(current_user.permissions or [])
    if permissions & DESIGN_ORDER_APPROVE_PERMISSIONS or _is_design_manager_user(current_user):
        return
    raise PermissionException(data="", message="该用户无此接口权限")


@design_order_controller.get(
    "/list",
    summary="获取设计订单列表",
    response_model=PageResponseModel[DesignOrderModel],
    dependencies=[UserInterfaceAuthDependency("design:order:list")],
)
async def get_design_order_list(
    request: Request,
    query_object: Annotated[DesignOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignOrderService.get_design_order_list_services(
        query_db,
        query_object,
        is_page=True,
        user_id=current_user.user.user_id if current_user and current_user.user else None,
        is_admin=_is_design_order_admin_override(current_user),
    )
    logger.info("获取设计订单列表成功")
    return ResponseUtil.success(model_content=result)


@design_order_controller.get(
    "/{request_id}",
    summary="获取设计订单详情",
    response_model=DataResponseModel[DesignOrderDetailModel],
    dependencies=[UserInterfaceAuthDependency("design:order:list")],
)
async def get_design_order_detail(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignOrderService.get_design_order_detail_services(
        query_db,
        request_id,
        user_id=current_user.user.user_id if current_user and current_user.user else None,
        is_admin=_is_design_order_admin_override(current_user),
    )
    logger.info("获取设计订单详情成功")
    return ResponseUtil.success(data=result)


@design_order_controller.delete(
    "/{request_id}",
    summary="删除设计订单",
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency("design:order:edit")],
)
@Log(title="设计订单删除", business_type=BusinessType.DELETE)
async def delete_design_order(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignOrderService.delete_design_order_services(
        query_db,
        request_id,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("删除设计订单成功")
    return ResponseUtil.success(data=result, msg="删除成功")


@design_order_controller.post(
    "/{request_id}/approve",
    summary="设计主管确认设计订单并转采购审批",
    response_model=DataResponseModel[dict],
)
@Log(title="设计订单转采购审批", business_type=BusinessType.UPDATE)
async def approve_design_order(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    _ensure_design_order_approve_auth(current_user)
    result = await DesignOrderService.approve_design_order_services(
        query_db,
        request_id,
        current_user.user.user_id if current_user and current_user.user else None,
        current_user.user.user_name if current_user and current_user.user else None,
        is_admin=_is_design_order_admin_override(current_user),
    )
    logger.info("设计订单审批通过成功")
    return ResponseUtil.success(data=result, msg="设计审批已通过")


@design_order_controller.post(
    "/{request_id}/resubmit",
    summary="Resubmit rejected design order",
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency("design:order:edit")],
)
@Log(title="Resubmit design order", business_type=BusinessType.UPDATE)
async def resubmit_design_order(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignOrderService.resubmit_design_order_services(
        query_db,
        request_id,
        current_user.user.user_id if current_user and current_user.user else None,
        current_user.user.user_name if current_user and current_user.user else None,
    )
    logger.info("Resubmit design order successfully")
    return ResponseUtil.success(data=result, msg="重新提交成功")


@design_order_controller.post(
    "/draft/{draft_id}/item/{seq}/scrap-decision",
    summary="保存设计草稿明细闲置料决策",
    response_model=DataResponseModel[dict],
)
@Log(title="设计草稿闲置料决策", business_type=BusinessType.UPDATE)
async def save_design_order_draft_scrap_decision(
    request: Request,
    draft_id: int,
    seq: int,
    model: DesignOrderItemScrapDecisionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    _ensure_design_order_approve_auth(current_user)
    result = await DesignOrderService.save_draft_scrap_decision_services(
        query_db,
        draft_id,
        seq,
        model,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("保存设计草稿明细闲置料决策成功")
    return ResponseUtil.success(data=result, msg="保存成功")


@design_order_controller.post(
    "/draft/{draft_id}/item/{seq}/scrap-release",
    summary="释放设计草稿明细闲置料占用",
    response_model=DataResponseModel[dict],
)
@Log(title="设计草稿闲置料释放", business_type=BusinessType.UPDATE)
async def release_design_order_draft_scrap_decision(
    request: Request,
    draft_id: int,
    seq: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    _ensure_design_order_approve_auth(current_user)
    result = await DesignOrderService.release_draft_scrap_decision_services(
        query_db,
        draft_id,
        seq,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("释放设计草稿明细闲置料占用成功")
    return ResponseUtil.success(data=result, msg="释放成功")


@design_order_controller.post(
    "/item/{detail_id}/scrap-decision",
    summary="保存设计订单明细闲置料决策",
    response_model=DataResponseModel[dict],
)
@Log(title="设计订单闲置料决策", business_type=BusinessType.UPDATE)
async def save_design_order_item_scrap_decision(
    request: Request,
    detail_id: int,
    model: DesignOrderItemScrapDecisionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    _ensure_design_order_approve_auth(current_user)
    result = await DesignOrderService.save_scrap_decision_services(
        query_db,
        detail_id,
        model,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("保存设计订单明细闲置料决策成功")
    return ResponseUtil.success(data=result, msg="保存成功")


@design_order_controller.post(
    "/item/{detail_id}/scrap-release",
    summary="释放设计订单明细闲置料占用",
    response_model=DataResponseModel[dict],
)
@Log(title="设计订单闲置料释放", business_type=BusinessType.UPDATE)
async def release_design_order_item_scrap_decision(
    request: Request,
    detail_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    _ensure_design_order_approve_auth(current_user)
    result = await DesignOrderService.release_scrap_decision_services(
        query_db,
        detail_id,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("释放设计订单明细闲置料占用成功")
    return ResponseUtil.success(data=result, msg="释放成功")


@design_order_controller.put(
    "/item/{detail_id}",
    summary="修改设计订单明细",
    response_model=DynamicResponseModel[DesignOrderItemDetailModel],
    dependencies=[UserInterfaceAuthDependency("design:order:edit")],
)
@Log(title="设计订单明细", business_type=BusinessType.UPDATE)
async def update_design_order_item(
    request: Request,
    detail_id: int,
    model: DesignOrderItemUpdateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignOrderService.update_design_order_item_services(
        query_db,
        detail_id,
        model,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info("修改设计订单明细成功")
    return ResponseUtil.success(data=result, msg="修改成功")
