import os
from typing import Annotated

from fastapi import Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiDecisionSyncResultModel,
    ProcurementAiStatusCallbackModel,
)
from module_admin.service.purchase_supplier_ai_conversation_service import (
    PurchaseSupplierAiConversationService,
)
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_decision_ai_callback_controller = APIRouterPro(
    prefix='/purchase/decision',
    order_num=21,
    tags=['Purchase Management - Decision AI Callback'],
)


def _callback_token() -> str:
    return (
        os.getenv('PROCUREMENT_AI_CALLBACK_TOKEN')
        or os.getenv('PROCUREMENT_AI_ADMIN_TOKEN')
        or 'change-me'
    ).strip()


@purchase_decision_ai_callback_controller.post(
    '/ai-status-callback',
    summary='Sync procurement AI decision/order status',
    response_model=DataResponseModel[ProcurementAiDecisionSyncResultModel],
)
async def sync_purchase_decision_ai_status_callback(
    request: Request,
    body: ProcurementAiStatusCallbackModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    x_admin_token: Annotated[str | None, Header(alias='x-admin-token')] = None,
) -> Response:
    del request
    if (x_admin_token or '').strip() != _callback_token():
        raise ServiceException(message='采购 AI 状态回调 Token 无效')

    result = await PurchaseSupplierAiConversationService.sync_decision_order_from_callback_services(
        query_db,
        body,
    )
    logger.info(
        '采购 AI 状态回调同步完成: group={} status={} synced={}',
        result.group_no,
        result.external_status,
        result.synced,
    )
    return ResponseUtil.success(data=result, msg='采购 AI 状态已同步')
