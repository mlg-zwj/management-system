from typing import Annotated

from fastapi import Request, Response

from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DynamicResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.service.procurement_handoff_service import ProcurementHandoffService
from utils.response_util import ResponseUtil


procurement_conversation_controller = APIRouterPro(
    prefix='/ai/procurement-conversation',
    order_num=23,
    tags=['AI Management - Procurement Agent Handoff'],
    dependencies=[PreAuthDependency()],
)


@procurement_conversation_controller.post(
    '/handoff',
    summary='Issue Agent embedded handoff ticket',
    response_model=DynamicResponseModel,
)
async def issue_procurement_conversation_handoff(
    request: Request,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    # ERP 只负责给嵌入式 Agent 发放登录交接票据，不再承载旧采购聊天会话。
    result = ProcurementHandoffService.issue_ticket(current_user)
    return ResponseUtil.success(data=result)
