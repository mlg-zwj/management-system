from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiConversationMessageModel,
    ProcurementAiConversationSendMessageModel,
    ProcurementAiQuoteDraftConfirmModel,
    ProcurementAiSupplierOrderConfirmModel,
    PurchaseSupplierAiConversationModel,
)
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter


class PurchaseSupplierAiConversationActionService:
    """供应商 AI 会话的消息、附件、报价确认和接单动作。"""

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @classmethod
    async def list_message_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        supplier_id: int | None = None,
        conversation_service=None,
    ) -> list[ProcurementAiConversationMessageModel]:
        service = cls._conversation_service(conversation_service)
        await service.detail_services(db, conversation_id, supplier_id=supplier_id)
        messages = await ProcurementAiAdapter.list_messages(conversation_id)
        await service._clear_unread(db, conversation_id, target='supplier' if supplier_id is not None else 'buyer')
        return messages

    @classmethod
    async def send_message_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: ProcurementAiConversationSendMessageModel,
        *,
        operator_id: int,
        operator_name: str | None,
        operator_role: str,
        supplier_id: int | None = None,
        conversation_service=None,
    ) -> ProcurementAiConversationMessageModel:
        service = cls._conversation_service(conversation_service)
        conversation = await service.detail_services(db, conversation_id, supplier_id=supplier_id)
        sent = await ProcurementAiAdapter.send_message(
            external_session_id=conversation_id,
            external_order_id=conversation.external_order_id,
            sender={
                'userId': operator_id,
                'userName': operator_name,
                'role': operator_role,
            },
            content=payload.content,
            attachments=payload.attachments,
        )
        await service._mark_message_sent(
            db,
            conversation,
            preview=payload.content,
            sender_role=operator_role,
        )
        await service._refresh_external_model(
            db,
            conversation,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        return sent

    @classmethod
    async def award_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        operator_id: int | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        del operator_id
        service = cls._conversation_service(conversation_service)
        conversation = await service.detail_services(db, conversation_id)
        if not conversation.external_order_id:
            raise ServiceException(message='采购 AI 会话缺少外部订单ID，无法确认下单')
        if conversation.status != 'quote_submitted':
            raise ServiceException(message='只有供应商已提交报价后，采购方才能确认下单')

        external_order = await ProcurementAiAdapter.award_order(conversation.external_order_id)
        model = service._map_external_order(external_order, service._model_context(conversation))
        updated = await service._upsert_conversation_index(db, model)
        await service._mark_award_sent(db, updated)
        return updated

    @classmethod
    async def upload_file_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        filename: str,
        content: bytes,
        content_type: str | None,
        supplier_id: int | None = None,
        conversation_service=None,
    ) -> dict[str, Any]:
        service = cls._conversation_service(conversation_service)
        await service.detail_services(db, conversation_id, supplier_id=supplier_id)
        uploaded = await ProcurementAiAdapter.upload_session_file(
            external_session_id=conversation_id,
            filename=filename,
            content=content,
            content_type=content_type,
            purpose='source',
        )
        await service._mark_system_preview(
            db,
            conversation_id,
            preview=f'供应商已上传报价文件：{filename}',
            unread_target='buyer',
        )
        return uploaded

    @classmethod
    async def confirm_quote_draft_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: ProcurementAiQuoteDraftConfirmModel,
        *,
        supplier_id: int | None = None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        conversation = await service.detail_services(db, conversation_id, supplier_id=supplier_id)
        order_id = payload.order_id or conversation.external_order_id
        if not order_id:
            raise ServiceException(message='缺少外部报价订单ID，无法确认报价草稿')
        external_order = await ProcurementAiAdapter.confirm_quote_draft(order_id=order_id, confirmed=payload.confirmed)
        model = service._map_external_order(external_order, service._model_context(conversation))
        updated = await service._upsert_conversation_index(db, model)
        await service._mark_system_preview(
            db,
            conversation_id,
            preview='供应商已确认提交报价' if payload.confirmed else '供应商已取消本次报价草稿',
            unread_target='buyer' if payload.confirmed else None,
        )
        return updated

    @classmethod
    async def confirm_supplier_order_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: ProcurementAiSupplierOrderConfirmModel,
        *,
        supplier_id: int | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        conversation = await service.detail_services(db, conversation_id, supplier_id=supplier_id)
        if not conversation.external_order_id:
            raise ServiceException(message='当前会话缺少外部订单ID，无法确认接单')
        if payload.accepted is False and not (payload.reason or '').strip():
            raise ServiceException(message='拒绝接单必须填写原因')

        external_order = await ProcurementAiAdapter.confirm_supplier_order(
            order_id=conversation.external_order_id,
            accepted=payload.accepted,
            reason=payload.reason,
        )
        model = service._map_external_order(external_order, service._model_context(conversation))
        updated = await service._upsert_conversation_index(db, model)
        updated = await service._sync_decision_order_after_supplier_confirm(
            db,
            external_order=external_order,
            conversation=updated,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        await service._sync_local_order_confirm_from_conversation(
            db,
            updated,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        return updated
