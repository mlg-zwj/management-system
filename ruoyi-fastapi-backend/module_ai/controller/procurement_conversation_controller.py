from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiConversationMessageModel,
    ProcurementAiConversationSendMessageModel,
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
    PurchaseSupplierAiConversationStatusModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.service.procurement_handoff_service import ProcurementHandoffService
from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService
from utils.response_util import ResponseUtil


procurement_conversation_controller = APIRouterPro(
    prefix='/ai/procurement-conversation',
    order_num=23,
    tags=['AI Management - Procurement Conversation'],
    dependencies=[PreAuthDependency()],
)


@procurement_conversation_controller.get(
    '/list',
    summary='List all procurement AI conversations',
    response_model=PageResponseModel[PurchaseSupplierAiConversationModel],
)
async def list_procurement_conversations(
    request: Request,
    query: Annotated[PurchaseSupplierAiConversationPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procurement_conversation_controller.post(
    '/handoff',
    summary='Issue Agent embedded handoff ticket',
    response_model=DynamicResponseModel,
)
async def issue_procurement_conversation_handoff(
    request: Request,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = ProcurementHandoffService.issue_ticket(current_user)
    return ResponseUtil.success(data=result)


@procurement_conversation_controller.get(
    '/{conversation_id}',
    summary='Get procurement AI conversation detail',
    response_model=DynamicResponseModel[PurchaseSupplierAiConversationModel],
)
async def get_procurement_conversation(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.detail_services(query_db, conversation_id)
    return ResponseUtil.success(data=result)


@procurement_conversation_controller.put(
    '/{conversation_id}/status',
    summary='Update procurement AI conversation status',
    response_model=DataResponseModel[PurchaseSupplierAiConversationModel],
)
async def update_procurement_conversation_status(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    payload: PurchaseSupplierAiConversationStatusModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.update_status_services(
        query_db,
        conversation_id,
        payload,
        operator_id=current_user.user.user_id,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@procurement_conversation_controller.get(
    '/{conversation_id}/messages',
    summary='List procurement AI conversation messages',
    response_model=DataResponseModel[list[ProcurementAiConversationMessageModel]],
)
async def list_procurement_conversation_messages(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_message_services(query_db, conversation_id)
    await query_db.commit()
    return ResponseUtil.success(data=result)


@procurement_conversation_controller.post(
    '/{conversation_id}/messages',
    summary='Send procurement AI conversation management message',
    response_model=DataResponseModel[ProcurementAiConversationMessageModel],
)
async def send_procurement_conversation_message(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    payload: ProcurementAiConversationSendMessageModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.send_message_services(
        query_db,
        conversation_id,
        payload,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
        operator_role='ai_admin',
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)
