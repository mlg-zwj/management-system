from typing import Annotated
from urllib.parse import quote

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiBuyerConfirmResultModel,
    ProcurementAiBuyerRejectModel,
    ProcurementAiConversationMessageModel,
    ProcurementAiConversationSendMessageModel,
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
    PurchaseSupplierAiConversationResolveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.response_util import ResponseUtil


purchase_ai_conversation_controller = APIRouterPro(
    prefix='/purchase/ai-conversation',
    order_num=22,
    tags=['Purchase Management - AI Conversation'],
    dependencies=[PreAuthDependency()],
)


@purchase_ai_conversation_controller.post(
    '/resolve',
    summary='Resolve purchase supplier AI conversation',
    response_model=DataResponseModel[PurchaseSupplierAiConversationModel],
)
async def resolve_purchase_ai_conversation(
    request: Request,
    payload: PurchaseSupplierAiConversationResolveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.resolve_services(
        query_db,
        payload,
        operator_id=current_user.user.user_id,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.get(
    '/list',
    summary='List purchase supplier AI conversations',
    response_model=PageResponseModel[PurchaseSupplierAiConversationModel],
)
async def list_purchase_ai_conversations(
    request: Request,
    query: Annotated[PurchaseSupplierAiConversationPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@purchase_ai_conversation_controller.get(
    '/{conversation_id}',
    summary='Get purchase supplier AI conversation detail',
    response_model=DynamicResponseModel[PurchaseSupplierAiConversationModel],
)
async def get_purchase_ai_conversation(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.detail_services(query_db, conversation_id)
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.get(
    '/{conversation_id}/messages',
    summary='List purchase supplier AI conversation messages',
    response_model=DataResponseModel[list[ProcurementAiConversationMessageModel]],
)
async def list_purchase_ai_conversation_messages(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_message_services(query_db, conversation_id)
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.post(
    '/{conversation_id}/messages',
    summary='Send purchase supplier AI conversation message',
    response_model=DataResponseModel[ProcurementAiConversationMessageModel],
)
async def send_purchase_ai_conversation_message(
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
        operator_role='buyer',
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.post(
    '/{conversation_id}/award',
    summary='Award quoted supplier and start supplier confirmation',
    response_model=DataResponseModel[PurchaseSupplierAiConversationModel],
)
async def award_purchase_ai_conversation(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.award_services(
        query_db,
        conversation_id,
        operator_id=current_user.user.user_id,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.post(
    '/{conversation_id}/confirm-order',
    summary='Confirm quote and create local purchase order',
    response_model=DataResponseModel[ProcurementAiBuyerConfirmResultModel],
)
async def confirm_purchase_ai_conversation_order(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.confirm_buyer_order_services(
        query_db,
        conversation_id,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.post(
    '/{conversation_id}/reject-order',
    summary='Reject supplier quote and close current conversation locally',
    response_model=DataResponseModel[PurchaseSupplierAiConversationModel],
)
async def reject_purchase_ai_conversation_order(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    payload: ProcurementAiBuyerRejectModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.reject_buyer_order_services(
        query_db,
        conversation_id,
        reason=payload.reason,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@purchase_ai_conversation_controller.get(
    '/documents/{document_id}/download',
    summary='Download procurement AI supplier document',
)
async def download_purchase_ai_conversation_document(
    request: Request,
    document_id: Annotated[str, Path(description='External document ID')],
) -> Response:
    content, content_type, filename = await ProcurementAiAdapter.download_supplier_document(document_id)
    return Response(
        content=content,
        media_type=content_type,
        headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
