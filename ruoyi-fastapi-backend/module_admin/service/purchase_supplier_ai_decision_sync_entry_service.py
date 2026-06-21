from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_supplier_ai_conversation_do import PurchaseSupplierAiConversationIndex
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiDecisionSyncResultModel,
    ProcurementAiStatusCallbackModel,
)
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.log_util import logger


class PurchaseSupplierAiDecisionSyncEntryService:
    """供应商 AI 决策同步的入口适配层。"""

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @classmethod
    def build_external_order_from_callback(
        cls,
        payload: ProcurementAiStatusCallbackModel,
        *,
        conversation_service=None,
    ) -> dict:
        service = cls._conversation_service(conversation_service)
        status = service._normalize_external_status(payload.status or payload.event_type)
        return {
            'id': payload.order_id or payload.external_order_id,
            'orderId': payload.order_id,
            'externalOrderId': payload.external_order_id,
            'external_inquiry_id': payload.external_inquiry_id,
            'externalInquiryId': payload.external_inquiry_id,
            'request_key': payload.request_key,
            'requestKey': payload.request_key,
            'supplier_code': payload.supplier_code,
            'supplierCode': payload.supplier_code,
            'supplier_name': payload.supplier_name,
            'supplierName': payload.supplier_name,
            'status': status,
            'delivery_due_at': payload.delivery_due_at,
            'deliveryDueAt': payload.delivery_due_at,
            'totalAmount': payload.total_amount,
            'latest_quote': payload.latest_quote,
            'latestQuote': payload.latest_quote,
            'items': payload.items,
            'payload': payload.payload,
        }

    @staticmethod
    async def list_pending_decision_rows(db: AsyncSession, *, limit: int = 200) -> list[PurchaseSupplierAiConversationIndex]:
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(
                PurchaseSupplierAiConversationIndex.biz_stage.in_(['decision', 'direct_order']),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
                PurchaseSupplierAiConversationIndex.supplier_visible == 1,
                or_(
                    PurchaseSupplierAiConversationIndex.status.is_(None),
                    PurchaseSupplierAiConversationIndex.status.notin_(
                        ['order_created', 'buyer_rejected', 'not_awarded', 'order_finished', 'order_cancelled']
                    ),
                ),
            )
            .order_by(PurchaseSupplierAiConversationIndex.updated_at.desc())
            .limit(int(limit or 200))
        )
        return list(result.scalars().all())

    @classmethod
    def external_order_matches_index(
        cls,
        external_order: dict,
        row: PurchaseSupplierAiConversationIndex,
        *,
        conversation_service=None,
    ) -> bool:
        service = cls._conversation_service(conversation_service)
        session_id = str(service._value(external_order, 'session_id', 'sessionId') or '')
        order_id = str(service._value(external_order, 'id') or '')
        return session_id == str(row.external_session_id) or bool(
            row.external_order_id and order_id == str(row.external_order_id)
        )

    @classmethod
    async def sync_decision_order_from_callback_services(
        cls,
        db: AsyncSession,
        payload: ProcurementAiStatusCallbackModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> ProcurementAiDecisionSyncResultModel:
        service = cls._conversation_service(conversation_service)
        external_order = cls.build_external_order_from_callback(payload, conversation_service=service)
        return await service._sync_decision_order_from_external_payload(
            db,
            external_order,
            operator_id=operator_id,
            operator_name=operator_name,
        )

    @classmethod
    async def sync_pending_decision_ai_orders_services(
        cls,
        db: AsyncSession,
        *,
        limit: int = 200,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> list[ProcurementAiDecisionSyncResultModel]:
        service = cls._conversation_service(conversation_service)
        sync_results: list[ProcurementAiDecisionSyncResultModel] = []
        for row in await cls.list_pending_decision_rows(db, limit=limit):
            if not row.supplier_code or not row.external_inquiry_id:
                continue
            try:
                external_rows = await ProcurementAiAdapter.list_orders(
                    supplier_code=row.supplier_code,
                    external_inquiry_id=row.external_inquiry_id,
                )
                model = service._index_to_model(row)
                for external_order in external_rows:
                    if not cls.external_order_matches_index(external_order, row, conversation_service=service):
                        continue
                    sync_result = await service._sync_decision_order_from_external_payload(
                        db,
                        external_order,
                        fallback_model=model,
                        operator_id=operator_id,
                        operator_name=operator_name,
                    )
                    if sync_result.group_id is not None:
                        sync_results.append(sync_result)
                    break
            except Exception as exc:
                logger.warning(
                    '采购 AI 决策状态兜底同步失败: session={} error={}',
                    row.external_session_id,
                    exc,
                )
        return sync_results
