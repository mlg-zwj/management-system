from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_ai_conversation_do import PurchaseSupplierAiConversationIndex
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
)
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter


class PurchaseSupplierAiConversationIndexService:
    """供应商 AI 会话本地索引、未读和列表投影。"""

    HARD_TERMINAL_STATUSES = {'buyer_rejected', 'not_awarded', 'order_rejected', 'order_finished', 'order_cancelled'}

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @classmethod
    async def _get_index_for_decision_sync(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
        group_id: int | None,
        supplier_id: int | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationIndex | None:
        service = cls._conversation_service(conversation_service)
        conditions = []
        if fallback_model and fallback_model.external_session_id:
            conditions.append(PurchaseSupplierAiConversationIndex.external_session_id == fallback_model.external_session_id)
        external_order_id = service._external_order_id(external_order)
        if external_order_id:
            conditions.append(PurchaseSupplierAiConversationIndex.external_order_id == external_order_id)
        if group_id is not None and supplier_id is not None:
            conditions.append(
                (PurchaseSupplierAiConversationIndex.group_id == int(group_id))
                & (PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id))
            )
        if not conditions:
            return None
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
                or_(*conditions),
            )
            .order_by(PurchaseSupplierAiConversationIndex.updated_at.desc())
        )
        return result.scalars().first()

    @classmethod
    async def _update_decision_sync_index(
        cls,
        db: AsyncSession,
        *,
        row: PurchaseSupplierAiConversationIndex | None,
        external_order: dict[str, Any],
        status: str,
        group: PurchaseRequestSplitGroup,
        supplier: Partner,
        order_id: int | None,
        order_no: str | None,
        preview: str | None = None,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        if row is None:
            session_id = service._value(external_order, 'session_id', 'sessionId')
            if not session_id:
                return
            row = PurchaseSupplierAiConversationIndex(
                external_session_id=str(session_id),
                unread_count_buyer=0,
                unread_count_supplier=0,
                supplier_visible=1,
                created_at=datetime.now(),
            )
            db.add(row)
        row.external_order_id = service._external_order_id(external_order) or row.external_order_id
        row.external_inquiry_id = str(getattr(group, 'group_no', None) or row.external_inquiry_id or '')
        row.request_key = service._value(external_order, 'request_key', 'requestKey') or row.request_key
        has_local_order = order_id is not None or bool(order_no)
        row.biz_stage = 'order' if status == 'order_accepted' and has_local_order else row.biz_stage or 'direct_order'
        row.group_id = int(group.id)
        row.group_no = group.group_no
        row.order_id = order_id if order_id is not None else row.order_id
        row.order_no = order_no or row.order_no
        row.supplier_id = int(supplier.id)
        row.supplier_code = supplier.partner_code
        row.supplier_name = supplier.partner_name
        row.status = status or row.status
        row.supplier_visible = 1
        row.last_message_preview = preview or row.last_message_preview
        row.updated_at = datetime.now()
        await db.flush()

    @classmethod
    async def _mark_order_created(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        order_id: int | None,
        order_no: str | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        row = await service._get_index_by_session(db, conversation.external_session_id or conversation.id or '')
        if row is None:
            row_model = await service._upsert_conversation_index(db, conversation)
            row = await service._get_index_by_session(db, row_model.external_session_id or '')
        if row is None:
            conversation.status = 'order_created'
            conversation.order_id = order_id or conversation.order_id
            conversation.order_no = order_no or conversation.order_no
            return conversation
        row.status = 'order_created'
        row.order_id = order_id if order_id is not None else row.order_id
        row.order_no = order_no or row.order_no
        row.last_message_preview = '采购方已确认下单，采购订单已生成'
        row.last_message_at = datetime.now()
        row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
        row.updated_at = datetime.now()
        await db.flush()
        return service._index_to_model(row, fallback=conversation)

    @classmethod
    async def _mark_other_group_conversations_not_awarded(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        selected_supplier_id: int | None,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        if not group_id or not selected_supplier_id:
            return
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex).where(
                PurchaseSupplierAiConversationIndex.group_id == int(group_id),
                PurchaseSupplierAiConversationIndex.supplier_id != int(selected_supplier_id),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
            )
        )
        rows = list(result.scalars().all())
        now = datetime.now()
        for row in rows:
            if row.status in service.HARD_TERMINAL_STATUSES:
                continue
            row.status = 'not_awarded'
            row.last_message_preview = row.last_message_preview or '该采购分组已下单给其他供应商'
            row.updated_at = now
        if rows:
            await db.flush()

    @classmethod
    async def _mark_order_conversation_terminal(
        cls,
        db: AsyncSession,
        order_id: int,
        supplier_id: int,
        status: str,
    ) -> None:
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex).where(
                PurchaseSupplierAiConversationIndex.order_id == int(order_id),
                PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
            )
        )
        rows = list(result.scalars().all())
        now = datetime.now()
        preview = '采购订单已结单' if status == 'order_finished' else '采购订单已取消'
        for row in rows:
            row.status = status
            row.last_message_preview = row.last_message_preview or preview
            row.updated_at = now
        if rows:
            await db.flush()

    @classmethod
    async def _list_supplier_index_rows(
        cls,
        db: AsyncSession,
        supplier_id: int,
    ) -> list[PurchaseSupplierAiConversationIndex]:
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(
                PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
            )
            .order_by(PurchaseSupplierAiConversationIndex.updated_at.desc())
        )
        return list(result.scalars().all())

    @classmethod
    async def _get_index_by_group_supplier(
        cls,
        db: AsyncSession,
        group_id: int,
        supplier_id: int,
    ) -> PurchaseSupplierAiConversationIndex | None:
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(
                PurchaseSupplierAiConversationIndex.group_id == int(group_id),
                PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id),
                PurchaseSupplierAiConversationIndex.is_deleted == 0,
            )
            .order_by(PurchaseSupplierAiConversationIndex.updated_at.desc())
        )
        return result.scalars().first()

    @classmethod
    async def _mark_system_preview(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        preview: str,
        unread_target: str | None = None,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        row = await service._get_index_by_session(db, conversation_id)
        if row is None:
            return
        row.last_message_preview = preview[:500]
        row.last_message_at = datetime.now()
        if unread_target == 'buyer':
            row.unread_count_buyer = int(row.unread_count_buyer or 0) + 1
        elif unread_target == 'supplier':
            row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
        row.updated_at = datetime.now()
        await db.flush()

    @classmethod
    async def _get_index_by_session(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        supplier_id: int | None = None,
    ) -> PurchaseSupplierAiConversationIndex | None:
        conditions = [
            PurchaseSupplierAiConversationIndex.external_session_id == str(conversation_id),
            PurchaseSupplierAiConversationIndex.is_deleted == 0,
        ]
        if supplier_id is not None:
            conditions.append(PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id))
            conditions.append(PurchaseSupplierAiConversationIndex.supplier_visible == 1)
        result = await db.execute(select(PurchaseSupplierAiConversationIndex).where(*conditions))
        return result.scalars().first()

    @classmethod
    async def _get_index_for_model(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
    ) -> PurchaseSupplierAiConversationIndex | None:
        if model.external_session_id:
            result = await db.execute(
                select(PurchaseSupplierAiConversationIndex).where(
                    PurchaseSupplierAiConversationIndex.external_session_id == model.external_session_id,
                    PurchaseSupplierAiConversationIndex.is_deleted == 0,
                )
            )
            row = result.scalars().first()
            if row:
                return row
        if model.supplier_id and model.external_order_id:
            result = await db.execute(
                select(PurchaseSupplierAiConversationIndex).where(
                    PurchaseSupplierAiConversationIndex.supplier_id == int(model.supplier_id),
                    PurchaseSupplierAiConversationIndex.external_order_id == str(model.external_order_id),
                    PurchaseSupplierAiConversationIndex.is_deleted == 0,
                )
            )
            return result.scalars().first()
        return None

    @classmethod
    async def _upsert_conversation_index(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
        *,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        if not model.external_session_id:
            return model
        row = await service._get_index_for_model(db, model)
        now = datetime.now()
        if row is None:
            row = PurchaseSupplierAiConversationIndex(
                external_session_id=model.external_session_id,
                unread_count_buyer=0,
                unread_count_supplier=0,
                supplier_visible=1,
                created_at=now,
            )
            db.add(row)

        row.external_order_id = model.external_order_id or row.external_order_id
        row.external_inquiry_id = model.external_inquiry_id or row.external_inquiry_id
        row.request_key = model.request_key or row.request_key
        row.external_provider = model.external_provider or row.external_provider or ProcurementAiAdapter.PROVIDER
        row.biz_stage = model.biz_stage or row.biz_stage
        row.group_id = model.group_id if model.group_id is not None else row.group_id
        row.group_no = model.group_no or row.group_no
        row.order_id = model.order_id if model.order_id is not None else row.order_id
        row.order_no = model.order_no or row.order_no
        row.supplier_id = model.supplier_id if model.supplier_id is not None else row.supplier_id
        row.supplier_code = model.supplier_code or row.supplier_code
        row.supplier_name = model.supplier_name or row.supplier_name
        row.status = model.status or row.status
        row.supplier_visible = 1
        row.updated_at = now
        await db.flush()
        return service._index_to_model(row, fallback=model)

    @classmethod
    async def _list_index_models(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None,
        context: dict[str, Any],
        conversation_service=None,
    ) -> list[PurchaseSupplierAiConversationModel]:
        service = cls._conversation_service(conversation_service)
        conditions = [
            PurchaseSupplierAiConversationIndex.is_deleted == 0,
            PurchaseSupplierAiConversationIndex.supplier_visible == 1,
        ]
        if supplier_id is not None:
            conditions.append(PurchaseSupplierAiConversationIndex.supplier_id == int(supplier_id))
        elif query_object.supplier_id:
            conditions.append(PurchaseSupplierAiConversationIndex.supplier_id == int(query_object.supplier_id))
        if query_object.group_id:
            conditions.append(PurchaseSupplierAiConversationIndex.group_id == int(query_object.group_id))
        if query_object.order_id:
            conditions.append(PurchaseSupplierAiConversationIndex.order_id == int(query_object.order_id))
        if query_object.biz_stage:
            conditions.append(PurchaseSupplierAiConversationIndex.biz_stage == query_object.biz_stage)
        if query_object.keyword:
            keyword = f'%{query_object.keyword}%'
            conditions.append(
                or_(
                    PurchaseSupplierAiConversationIndex.order_no.like(keyword),
                    PurchaseSupplierAiConversationIndex.group_no.like(keyword),
                    PurchaseSupplierAiConversationIndex.external_inquiry_id.like(keyword),
                    PurchaseSupplierAiConversationIndex.supplier_code.like(keyword),
                    PurchaseSupplierAiConversationIndex.supplier_name.like(keyword),
                    PurchaseSupplierAiConversationIndex.external_session_id.like(keyword),
                )
            )
        result = await db.execute(
            select(PurchaseSupplierAiConversationIndex)
            .where(*conditions)
            .order_by(
                PurchaseSupplierAiConversationIndex.last_message_at.desc(),
                PurchaseSupplierAiConversationIndex.updated_at.desc(),
                PurchaseSupplierAiConversationIndex.id.desc(),
            )
        )
        return [service._index_to_model(row, context=context) for row in result.scalars().all()]

    @classmethod
    async def _clear_unread(cls, db: AsyncSession, conversation_id: str, *, target: str, conversation_service=None) -> None:
        service = cls._conversation_service(conversation_service)
        row = await service._get_index_by_session(db, conversation_id)
        if row is None:
            return
        if target == 'supplier':
            row.unread_count_supplier = 0
        else:
            row.unread_count_buyer = 0
        row.updated_at = datetime.now()
        await db.flush()

    @classmethod
    async def _mark_message_sent(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        preview: str,
        sender_role: str,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        row_model = await service._upsert_conversation_index(db, conversation)
        row = await service._get_index_by_session(db, row_model.external_session_id or '')
        if row is None:
            return
        row.last_message_preview = preview[:500]
        row.last_message_at = datetime.now()
        if sender_role == 'supplier':
            row.unread_count_buyer = int(row.unread_count_buyer or 0) + 1
        else:
            row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
        row.updated_at = datetime.now()
        await db.flush()

    @classmethod
    async def _mark_award_sent(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        row = await service._get_index_by_session(db, conversation.external_session_id or '')
        if row is None:
            return
        row.last_message_preview = '采购方已确认下单，等待供应商确认接单。'
        row.last_message_at = datetime.now()
        row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
        row.updated_at = datetime.now()
        await db.flush()

    @classmethod
    def _index_to_model(
        cls,
        row: PurchaseSupplierAiConversationIndex,
        *,
        context: dict[str, Any] | None = None,
        fallback: PurchaseSupplierAiConversationModel | None = None,
    ) -> PurchaseSupplierAiConversationModel:
        context = context or {}
        return PurchaseSupplierAiConversationModel(
            id=row.external_session_id,
            biz_stage=row.biz_stage or context.get('biz_stage') or (fallback.biz_stage if fallback else None),
            group_id=row.group_id if row.group_id is not None else context.get('group_id'),
            group_no=row.group_no or context.get('group_no'),
            order_id=row.order_id if row.order_id is not None else context.get('order_id'),
            order_no=row.order_no or context.get('order_no') or (fallback.order_no if fallback else None),
            supplier_id=row.supplier_id if row.supplier_id is not None else context.get('supplier_id'),
            supplier_code=row.supplier_code or context.get('supplier_code') or (fallback.supplier_code if fallback else None),
            supplier_name=row.supplier_name or context.get('supplier_name') or (fallback.supplier_name if fallback else None),
            external_provider=row.external_provider or ProcurementAiAdapter.PROVIDER,
            external_session_id=row.external_session_id,
            external_order_id=row.external_order_id or (fallback.external_order_id if fallback else None),
            external_inquiry_id=row.external_inquiry_id or (fallback.external_inquiry_id if fallback else None),
            request_key=row.request_key or (fallback.request_key if fallback else None),
            status=row.status or (fallback.status if fallback else 'unknown'),
            last_message_at=row.last_message_at,
            last_message_preview=row.last_message_preview,
            unread_count_buyer=int(row.unread_count_buyer or 0),
            unread_count_supplier=int(row.unread_count_supplier or 0),
            created_at=row.created_at or (fallback.created_at if fallback else None),
            updated_at=row.updated_at or (fallback.updated_at if fallback else None),
        )

    @classmethod
    def _page_models(
        cls,
        models: list[PurchaseSupplierAiConversationModel],
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        is_page: bool,
    ) -> PageModel[PurchaseSupplierAiConversationModel] | list[PurchaseSupplierAiConversationModel]:
        if not is_page:
            return models
        page_num = max(int(query_object.page_num or 1), 1)
        page_size = max(int(query_object.page_size or 10), 1)
        start = (page_num - 1) * page_size
        return PageModel(
            rows=models[start : start + page_size],
            pageNum=page_num,
            pageSize=page_size,
            total=len(models),
            hasNext=start + page_size < len(models),
        )

    @classmethod
    def _filter_models(
        cls,
        models: list[PurchaseSupplierAiConversationModel],
        query_object: PurchaseSupplierAiConversationPageQueryModel,
    ) -> list[PurchaseSupplierAiConversationModel]:
        result = models
        if query_object.biz_stage:
            result = [item for item in result if item.biz_stage == query_object.biz_stage]
        if query_object.status:
            result = [item for item in result if item.status == query_object.status]
        if query_object.keyword:
            keyword = query_object.keyword.lower()
            result = [
                item
                for item in result
                if keyword
                in ' '.join(
                    [
                        item.order_no or '',
                        item.group_no or '',
                        item.external_inquiry_id or '',
                        item.supplier_code or '',
                        item.supplier_name or '',
                        item.external_session_id or '',
                    ]
                ).lower()
            ]
        return result

    @classmethod
    def _model_context(cls, model: PurchaseSupplierAiConversationModel) -> dict[str, Any]:
        return {
            'biz_stage': model.biz_stage,
            'group_id': model.group_id,
            'group_no': model.group_no,
            'order_id': model.order_id,
            'order_no': model.order_no,
            'supplier_id': model.supplier_id,
            'supplier_code': model.supplier_code,
            'supplier_name': model.supplier_name,
        }
