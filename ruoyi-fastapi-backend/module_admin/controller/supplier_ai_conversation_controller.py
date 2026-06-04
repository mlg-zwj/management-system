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
    PurchaseSupplierAiConversationResolveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from utils.response_util import ResponseUtil


supplier_ai_conversation_controller = APIRouterPro(
    prefix='/supplier/ai-conversation',
    order_num=31,
    tags=['Supplier Portal - AI Conversation'],
    dependencies=[PreAuthDependency()],
)


def _current_partner_id(current_user: CurrentUserModel) -> int:
    return PurchaseSupplierDeliveryService.require_supplier_partner_id(getattr(current_user.user, 'partner_id', None))


@supplier_ai_conversation_controller.post(
    '/resolve',
    summary='Resolve supplier AI conversation',
    response_model=DataResponseModel[PurchaseSupplierAiConversationModel],
)
async def resolve_supplier_ai_conversation(
    request: Request,
    payload: PurchaseSupplierAiConversationResolveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    partner_id = _current_partner_id(current_user)
    payload.supplier_id = partner_id
    result = await PurchaseSupplierAiConversationService.resolve_services(
        query_db,
        payload,
        operator_id=current_user.user.user_id,
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@supplier_ai_conversation_controller.get(
    '/list',
    summary='List supplier AI conversations',
    response_model=PageResponseModel[PurchaseSupplierAiConversationModel],
)
async def list_supplier_ai_conversations(
    request: Request,
    query: Annotated[PurchaseSupplierAiConversationPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_services(
        query_db,
        query,
        supplier_id=_current_partner_id(current_user),
        is_page=True,
    )
    return ResponseUtil.success(model_content=result)


@supplier_ai_conversation_controller.get(
    '/{conversation_id}',
    summary='Get supplier AI conversation detail',
    response_model=DynamicResponseModel[PurchaseSupplierAiConversationModel],
)
async def get_supplier_ai_conversation(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.detail_services(
        query_db,
        conversation_id,
        supplier_id=_current_partner_id(current_user),
    )
    return ResponseUtil.success(data=result)


@supplier_ai_conversation_controller.get(
    '/{conversation_id}/messages',
    summary='List supplier AI conversation messages',
    response_model=DataResponseModel[list[ProcurementAiConversationMessageModel]],
)
async def list_supplier_ai_conversation_messages(
    request: Request,
    conversation_id: Annotated[str, Path(description='External session ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierAiConversationService.list_message_services(
        query_db,
        conversation_id,
        supplier_id=_current_partner_id(current_user),
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)


@supplier_ai_conversation_controller.post(
    '/{conversation_id}/messages',
    summary='Send supplier AI conversation message',
    response_model=DataResponseModel[ProcurementAiConversationMessageModel],
)
async def send_supplier_ai_conversation_message(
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
        operator_role='supplier',
        supplier_id=_current_partner_id(current_user),
    )
    await query_db.commit()
    return ResponseUtil.success(data=result)
