from __future__ import annotations

import sys
from datetime import datetime
from typing import Any

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiBuyerConfirmResultModel,
    PurchaseSupplierAiConversationModel,
)
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter


class PurchaseSupplierAiBuyerOrderService:
    """采购方在供应商 AI 会话里的确认下单与拒绝报价。"""

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @staticmethod
    def _facade_module_attr(conversation_service, name: str, fallback):
        if conversation_service is None:
            return fallback
        module_name = getattr(conversation_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def confirm_buyer_order_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        operator_id: int,
        operator_name: str | None,
        conversation_service=None,
    ) -> ProcurementAiBuyerConfirmResultModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        purchase_decision_service = cls._facade_module_attr(service, 'PurchaseDecisionService', PurchaseDecisionService)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        purchase_decision_confirm_model = cls._facade_module_attr(
            service,
            'PurchaseDecisionConfirmModel',
            PurchaseDecisionConfirmModel,
        )

        conversation = await service.detail_services(db, conversation_id)
        if conversation.status != 'quote_submitted':
            raise ServiceException(message='只有供应商提交正式报价后，采购方才能确认下单')
        if not conversation.group_id:
            raise ServiceException(message='当前会话缺少采购决策分组ID，无法生成采购订单')
        if not conversation.supplier_id:
            raise ServiceException(message='当前会话缺少供应商ID，无法生成采购订单')
        if not conversation.external_order_id:
            raise ServiceException(message='当前会话缺少外部报价订单ID，无法生成采购订单')

        external_order = await procurement_ai_adapter.get_order(
            order_id=conversation.external_order_id,
            supplier_code=conversation.supplier_code,
            external_inquiry_id=conversation.external_inquiry_id,
        )
        quote_artifact = await service._latest_quote_artifact(
            conversation.external_session_id or conversation_id,
            conversation.external_order_id,
        )
        latest_quote = external_order.get('latest_quote') if isinstance(external_order.get('latest_quote'), dict) else {}
        total_amount = service._number(
            quote_artifact.get('totalAmount') if quote_artifact else latest_quote.get('total_amount'),
            default=0,
        )
        if total_amount <= 0:
            raise ServiceException(message='外部报价缺少有效总价，无法生成采购订单')

        group = await service._get_group(db, int(conversation.group_id))
        await service._sync_quote_artifact_to_group_details(db, int(conversation.group_id), quote_artifact)
        normalized_status = (getattr(group, 'group_status', None) or '').strip()
        if normalized_status == status_registry.GROUP_STATUS_ORDERED:
            updated = await service._mark_order_created(
                db,
                conversation,
                order_id=int(getattr(group, 'order_id')) if getattr(group, 'order_id', None) is not None else None,
                order_no=getattr(group, 'order_no', None),
            )
            await service._mark_other_group_conversations_not_awarded(
                db,
                group_id=conversation.group_id,
                selected_supplier_id=conversation.supplier_id,
            )
            return ProcurementAiBuyerConfirmResultModel(
                conversation=updated,
                order_id=updated.order_id,
                order_no=updated.order_no,
            )

        if normalized_status != status_registry.GROUP_STATUS_DECISION_CONFIRMED:
            await purchase_decision_service.confirm_group_decision_services(
                db,
                group_id=int(conversation.group_id),
                payload=purchase_decision_confirm_model(
                    supplier_id=int(conversation.supplier_id),
                    delivery_date=getattr(group, 'delivery_date', None)
                    or service._parse_datetime(external_order.get('delivery_due_at') or external_order.get('deliveryDueAt'))
                    or datetime.now(),
                    pricing_mode=getattr(group, 'pricing_mode', None) or 'quote_excel',
                    suggested_price=total_amount,
                    final_confirmed_price=total_amount,
                    pricing_remark='AI报价表确认下单',
                ),
                operator_id=operator_id,
                operator_name=operator_name,
            )

        order_result = await purchase_decision_service.create_purchase_order_from_group_services(
            db,
            group_id=int(conversation.group_id),
            operator_id=operator_id,
            operator_name=operator_name,
        )
        first_order = order_result.orders[0] if getattr(order_result, 'orders', None) else None
        order_id = int(getattr(first_order, 'order_id')) if first_order and getattr(first_order, 'order_id', None) else None
        order_no = getattr(first_order, 'order_no', None) if first_order else None
        updated = await service._mark_order_created(db, conversation, order_id=order_id, order_no=order_no)
        await service._mark_other_group_conversations_not_awarded(
            db,
            group_id=conversation.group_id,
            selected_supplier_id=conversation.supplier_id,
        )
        await procurement_ai_adapter.send_message(
            external_session_id=conversation_id,
            external_order_id=conversation.external_order_id,
            sender={'userId': operator_id, 'userName': operator_name, 'role': 'buyer'},
            content=f'采购方已确认下单，采购订单{(" " + order_no) if order_no else ""}已生成。',
            attachments=[],
        )
        await service._mark_system_preview(
            db,
            conversation_id,
            preview='采购方已确认下单，采购订单已生成',
            unread_target='supplier',
        )
        return ProcurementAiBuyerConfirmResultModel(conversation=updated, order_id=order_id, order_no=order_no)

    @classmethod
    async def reject_buyer_order_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        reason: str | None,
        operator_id: int,
        operator_name: str | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        candidate_model = cls._facade_module_attr(
            service,
            'PurchaseRequestGroupSupplierCandidate',
            PurchaseRequestGroupSupplierCandidate,
        )

        conversation = await service.detail_services(db, conversation_id)
        if conversation.status == 'buyer_rejected':
            return conversation
        content = '采购方已拒绝本次报价，本次会话结束。'
        clean_reason = (reason or '').strip()
        if clean_reason:
            content = f'{content}拒绝原因：{clean_reason}'
        await procurement_ai_adapter.send_message(
            external_session_id=conversation_id,
            external_order_id=conversation.external_order_id,
            sender={'userId': operator_id, 'userName': operator_name, 'role': 'buyer'},
            content=content,
            attachments=[],
        )
        if conversation.group_id and conversation.supplier_id:
            await db.execute(
                update(candidate_model)
                .where(
                    candidate_model.split_group_id == int(conversation.group_id),
                    candidate_model.partner_id == int(conversation.supplier_id),
                )
                .values(status='rejected', updated_by=operator_id, updated_at=datetime.now())
            )
        row = await service._get_index_by_session(db, conversation_id)
        if row is not None:
            row.status = 'buyer_rejected'
            row.last_message_preview = content
            row.last_message_at = datetime.now()
            row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
            row.updated_at = datetime.now()
            await db.flush()
            return service._index_to_model(row, fallback=conversation)
        conversation.status = 'buyer_rejected'
        return await service._upsert_conversation_index(db, conversation)
