from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.dept_dao import DeptDao
from module_admin.dao.role_dao import RoleDao
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_supplier_ai_conversation_do import PurchaseSupplierAiConversationIndex
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import (
    PurchaseRequestSplitGroup,
    PurchaseRequestSplitGroupDetail,
)
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.do.role_do import SysRole
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiActiveOrderSyncResultModel,
    ProcurementAiBuyerConfirmResultModel,
    ProcurementAiConversationMessageModel,
    ProcurementAiConversationSendMessageModel,
    ProcurementAiDecisionSyncResultModel,
    ProcurementAiQuoteDraftConfirmModel,
    ProcurementAiStatusCallbackModel,
    ProcurementAiSupplierOrderConfirmModel,
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
    PurchaseSupplierAiConversationResolveModel,
    PurchaseSupplierAiConversationStatusModel,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import SupplierOrderConfirmModel
from module_admin.entity.vo.user_vo import UserModel, UserRoleModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_supplier_ai_conversation_index_service import PurchaseSupplierAiConversationIndexService
from module_admin.service.purchase_supplier_ai_decision_sync_service import PurchaseSupplierAiDecisionSyncService
from module_admin.service.purchase_supplier_ai_user_service import PurchaseSupplierAiUserService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.pwd_util import PwdUtil
from utils.log_util import logger


class PurchaseSupplierAiConversationService:
    VALID_STAGES = {'decision', 'order', 'direct_order'}
    HARD_TERMINAL_STATUSES = {'buyer_rejected', 'not_awarded', 'order_rejected', 'order_finished', 'order_cancelled'}
    DEFAULT_SUPPLIER_ROLE_ID = 40
    DEFAULT_SUPPLIER_DEPT_ID = 100
    DEFAULT_SUPPLIER_PASSWORD = '123456'
    AI_SYNC_OPERATOR_ID = 1
    AI_SYNC_OPERATOR_NAME = 'AI会话同步'

    @classmethod
    def _normalize_stage(cls, stage: str | None) -> str:
        normalized = (stage or 'order').strip()
        if normalized not in cls.VALID_STAGES:
            raise ServiceException(message='采购会话阶段不正确')
        return normalized

    @classmethod
    async def _get_order(cls, db: AsyncSession, order_id: int) -> PurchaseOrder:
        result = await db.execute(
            select(PurchaseOrder).where(PurchaseOrder.id == int(order_id), PurchaseOrder.is_deleted == 0)
        )
        order = result.scalars().first()
        if not order:
            raise ServiceException(message='采购订单不存在')
        return order

    @classmethod
    async def _get_group(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup:
        result = await db.execute(
            select(PurchaseRequestSplitGroup).where(
                PurchaseRequestSplitGroup.id == int(group_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
        )
        group = result.scalars().first()
        if not group:
            raise ServiceException(message='采购决策分组不存在')
        return group

    @classmethod
    async def _get_group_by_order_id(cls, db: AsyncSession, order_id: int) -> PurchaseRequestSplitGroup | None:
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.order_id == int(order_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .order_by(PurchaseRequestSplitGroup.created_at.desc())
        )
        return result.scalars().first()

    @classmethod
    async def _get_partner(cls, db: AsyncSession, supplier_id: int) -> Partner:
        result = await db.execute(select(Partner).where(Partner.id == int(supplier_id), Partner.is_deleted == 0))
        partner = result.scalars().first()
        if not partner:
            raise ServiceException(message='供应商不存在')
        if not partner.partner_code:
            raise ServiceException(message='供应商缺少编码，无法调用采购 AI 服务')
        return partner

    @classmethod
    async def _get_active_supplier_user(cls, db: AsyncSession, supplier_id: int) -> SysUser | None:
        return await PurchaseSupplierAiUserService._get_active_supplier_user(db, supplier_id)

    @classmethod
    async def _get_active_role_by_keys(cls, db: AsyncSession, role_keys: list[str]) -> SysRole | None:
        return await PurchaseSupplierAiUserService._get_active_role_by_keys(db, role_keys)

    @classmethod
    async def _resolve_supplier_role(cls, db: AsyncSession) -> SysRole:
        return await PurchaseSupplierAiUserService._resolve_supplier_role(db, conversation_service=cls)

    @classmethod
    async def _resolve_supplier_dept_id(cls, db: AsyncSession) -> int | None:
        return await PurchaseSupplierAiUserService._resolve_supplier_dept_id(db, conversation_service=cls)

    @staticmethod
    def _supplier_user_base_name(partner: Partner) -> str:
        return PurchaseSupplierAiUserService._supplier_user_base_name(partner)

    @classmethod
    async def _resolve_unique_supplier_user_name(cls, db: AsyncSession, partner: Partner) -> str:
        return await PurchaseSupplierAiUserService._resolve_unique_supplier_user_name(
            db,
            partner,
            conversation_service=cls,
        )

    @classmethod
    async def _ensure_supplier_user(cls, db: AsyncSession, partner: Partner, *, operator_id: int | None) -> SysUser:
        return await PurchaseSupplierAiUserService._ensure_supplier_user(
            db,
            partner,
            operator_id=operator_id,
            conversation_service=cls,
        )

    @classmethod
    async def _assert_group_supplier(cls, db: AsyncSession, group_id: int, supplier_id: int) -> None:
        candidate = await db.execute(
            select(PurchaseRequestGroupSupplierCandidate.id).where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(group_id),
                PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier_id),
            )
        )
        if candidate.scalar_one_or_none() is None:
            group = await cls._get_group(db, group_id)
            if int(group.supplier_id or 0) == int(supplier_id):
                return
            candidates = await PurchaseDecisionService._get_or_rebuild_group_candidates(db, int(group_id), group)
            for item in candidates:
                partner_id = getattr(item, 'partner_id', None)
                if partner_id is not None and int(partner_id) == int(supplier_id):
                    return
            if int(group.supplier_id or 0) != int(supplier_id):
                raise ServiceException(message='该供应商不属于当前采购决策分组')

    @classmethod
    async def resolve_services(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        *,
        operator_id: int | None,
    ) -> PurchaseSupplierAiConversationModel:
        stage = cls._normalize_stage(payload.biz_stage)
        if stage in {'decision', 'direct_order'}:
            locked_conversation = await cls._resolve_locked_group_conversation(db, payload, operator_id=operator_id)
            if locked_conversation is not None:
                return locked_conversation
        context = await cls._build_context(db, payload, stage)
        partner = context.get('partner')
        if partner is None:
            supplier_id = int(context.get('supplier_id') or 0)
            if not supplier_id:
                raise ServiceException(message='采购会话缺少供应商信息')
            partner = await cls._get_partner(db, supplier_id)
            context['partner'] = partner
        await cls._ensure_supplier_user(db, partner, operator_id=operator_id)
        if stage in {'decision', 'direct_order'}:
            external_order = await ProcurementAiAdapter.resolve_supplier_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
            )
        else:
            external_order = await ProcurementAiAdapter.resolve_order_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
                delivery_due_at=context.get('delivery_due_at'),
                items=context['items'],
            )
        model = cls._map_external_order(external_order, context)
        return await cls._upsert_conversation_index(db, model)

    @classmethod
    async def list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None = None,
        is_page: bool = True,
    ) -> PageModel[PurchaseSupplierAiConversationModel] | list[PurchaseSupplierAiConversationModel]:
        supplier_code: str | None = None
        local_context: dict[str, Any] = {'biz_stage': query_object.biz_stage or 'order'}

        bound_supplier_id = supplier_id or query_object.supplier_id
        if bound_supplier_id:
            partner = await cls._get_partner(db, int(bound_supplier_id))
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )

        external_inquiry_id: str | None = None
        if query_object.order_id:
            order = await cls._get_order(db, int(query_object.order_id))
            source_group = await cls._get_group_by_order_id(db, int(order.id))
            external_inquiry_id = source_group.group_no if source_group else order.order_no
            local_context.update(
                {
                    'biz_stage': 'order',
                    'order_id': int(order.id),
                    'order_no': order.order_no,
                    'group_id': int(source_group.id) if source_group else None,
                    'group_no': source_group.group_no if source_group else None,
                    'supplier_id': int(order.partner_id) if order.partner_id else local_context.get('supplier_id'),
                    'supplier_name': order.partner_name,
                }
            )
            if not supplier_code and order.partner_id:
                partner = await cls._get_partner(db, int(order.partner_id))
                supplier_code = partner.partner_code
                local_context.update({'supplier_code': supplier_code})
        elif query_object.group_id:
            group = await cls._get_group(db, int(query_object.group_id))
            external_inquiry_id = group.group_no
            local_context.update(
                {
                    'biz_stage': 'decision',
                    'group_id': int(group.id),
                    'group_no': group.group_no,
                    'order_id': int(group.order_id) if group.order_id else None,
                    'order_no': group.order_no,
                    'supplier_name': group.supplier_name,
                }
            )

        indexed_models = await cls._list_index_models(
            db,
            query_object,
            supplier_id=bound_supplier_id,
            context=local_context,
        )
        if indexed_models:
            refreshed_models: list[PurchaseSupplierAiConversationModel] = []
            for item in indexed_models:
                try:
                    refreshed_models.append(await cls._refresh_external_model(db, item))
                except ServiceException:
                    refreshed_models.append(item)
            indexed_models = refreshed_models
            indexed_models = cls._filter_models(indexed_models, query_object)
            return cls._page_models(indexed_models, query_object, is_page=is_page)

        rows = await ProcurementAiAdapter.list_orders(
            supplier_code=supplier_code,
            external_inquiry_id=external_inquiry_id,
        )
        models = [cls._map_external_order(row, local_context) for row in rows]
        models = cls._filter_models(models, query_object)
        return cls._page_models(models, query_object, is_page=is_page)

    @classmethod
    async def sync_active_supplier_order_conversations_services(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> ProcurementAiActiveOrderSyncResultModel:
        partner = await cls._get_partner(db, int(supplier_id))
        from module_admin.service.purchase_order_service import PurchaseOrderService

        accepted_order_ids: list[int] = []
        rejected_order_ids: list[int] = []
        refreshed_conversation_ids: list[str] = []
        tracker = {
            'accepted_order_ids': accepted_order_ids,
            'rejected_order_ids': rejected_order_ids,
        }

        existing_rows = await cls._list_supplier_index_rows(db, int(partner.id))
        for row in existing_rows:
            model = cls._index_to_model(
                row,
                context={
                    'supplier_id': int(partner.id),
                    'supplier_code': partner.partner_code,
                    'supplier_name': partner.partner_name,
                },
            )
            if model.status in cls.HARD_TERMINAL_STATUSES:
                continue
            try:
                refreshed = await cls._refresh_external_model(
                    db,
                    model,
                    operator_id=operator_id,
                    operator_name=operator_name,
                    sync_tracker=tracker,
                )
            except Exception:
                continue
            if refreshed.id:
                refreshed_conversation_ids.append(str(refreshed.id))

        query = PurchaseOrderPageQueryModel(
            page_num=1,
            page_size=500,
            partner_id=int(partner.id),
            supplier_confirm_status=PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED,
        )
        orders = await PurchaseOrderService.get_purchase_order_list_services(db, query, is_page=False)
        active_order_ids: list[int] = []
        closed_order_ids: list[int] = []
        synced_conversation_ids: list[str] = []

        for order in orders:
            order_id = int(cls._value(order, 'id') or 0)
            if not order_id:
                continue
            order_status = int(cls._value(order, 'status') or 0)
            current_stage_code = str(cls._value(order, 'currentStageCode', 'current_stage_code') or '')
            if order_status == PurchaseStatusRegistry.ORDER_STATUS_CANCELLED:
                closed_order_ids.append(order_id)
                await cls._mark_order_conversation_terminal(db, order_id, int(partner.id), 'order_cancelled')
                continue
            if order_status == PurchaseStatusRegistry.ORDER_STATUS_FINISHED or current_stage_code == 'finish_inbound':
                closed_order_ids.append(order_id)
                await cls._mark_order_conversation_terminal(db, order_id, int(partner.id), 'order_finished')
                continue

            active_order_ids.append(order_id)
            try:
                conversation = await cls.resolve_services(
                    db,
                    PurchaseSupplierAiConversationResolveModel(
                        biz_stage='order',
                        order_id=order_id,
                        supplier_id=int(partner.id),
                    ),
                    operator_id=operator_id,
                )
            except Exception:
                continue
            if conversation.id:
                synced_conversation_ids.append(str(conversation.id))

        return ProcurementAiActiveOrderSyncResultModel(
            active_order_ids=active_order_ids,
            synced_conversation_ids=synced_conversation_ids,
            closed_order_ids=closed_order_ids,
            accepted_order_ids=accepted_order_ids,
            rejected_order_ids=rejected_order_ids,
            refreshed_conversation_ids=refreshed_conversation_ids,
            last_synced_at=datetime.now(),
            has_active_orders=bool(active_order_ids),
        )

    @classmethod
    async def sync_decision_order_from_callback_services(
        cls,
        db: AsyncSession,
        payload: ProcurementAiStatusCallbackModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> ProcurementAiDecisionSyncResultModel:
        return await PurchaseSupplierAiDecisionSyncService.sync_decision_order_from_callback_services(
            db,
            payload,
            operator_id=operator_id,
            operator_name=operator_name,
            conversation_service=cls,
        )

    @classmethod
    async def sync_pending_decision_ai_orders_services(
        cls,
        db: AsyncSession,
        *,
        limit: int = 200,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> list[ProcurementAiDecisionSyncResultModel]:
        return await PurchaseSupplierAiDecisionSyncService.sync_pending_decision_ai_orders_services(
            db,
            limit=limit,
            operator_id=operator_id,
            operator_name=operator_name,
            conversation_service=cls,
        )

    @classmethod
    async def detail_services(
        cls, db: AsyncSession, conversation_id: str, *, supplier_id: int | None = None
    ) -> PurchaseSupplierAiConversationModel:
        supplier_code = None
        local_context: dict[str, Any] = {}
        if supplier_id is not None:
            partner = await cls._get_partner(db, supplier_id)
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )
        indexed = await cls._get_index_by_session(db, conversation_id, supplier_id=supplier_id)
        if indexed is not None:
            return await cls._refresh_external_model(db, cls._index_to_model(indexed, context=local_context))
        rows = await ProcurementAiAdapter.list_orders(supplier_code=supplier_code)
        for row in rows:
            session_id = cls._value(row, 'session_id', 'sessionId')
            if str(session_id or '') == str(conversation_id):
                model = cls._map_external_order(row, local_context)
                return await cls._upsert_conversation_index(db, model)
        raise ServiceException(message='采购 AI 会话不存在或无权访问')

    @classmethod
    async def update_status_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: PurchaseSupplierAiConversationStatusModel,
        *,
        operator_id: int | None,
    ) -> PurchaseSupplierAiConversationModel:
        del db, conversation_id, payload, operator_id
        raise ServiceException(message='会话状态由采购 AI 服务维护，本系统不单独更新')

    @classmethod
    async def list_message_services(
        cls, db: AsyncSession, conversation_id: str, *, supplier_id: int | None = None
    ) -> list[ProcurementAiConversationMessageModel]:
        await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        messages = await ProcurementAiAdapter.list_messages(conversation_id)
        await cls._clear_unread(db, conversation_id, target='supplier' if supplier_id is not None else 'buyer')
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
    ) -> ProcurementAiConversationMessageModel:
        conversation = await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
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
        await cls._mark_message_sent(
            db,
            conversation,
            preview=payload.content,
            sender_role=operator_role,
        )
        await cls._refresh_external_model(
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
    ) -> PurchaseSupplierAiConversationModel:
        del operator_id
        conversation = await cls.detail_services(db, conversation_id)
        if not conversation.external_order_id:
            raise ServiceException(message='采购 AI 会话缺少外部订单ID，无法确认下单')
        if conversation.status != 'quote_submitted':
            raise ServiceException(message='只有供应商已提交报价后，采购方才能确认下单')

        external_order = await ProcurementAiAdapter.award_order(conversation.external_order_id)
        model = cls._map_external_order(external_order, cls._model_context(conversation))
        updated = await cls._upsert_conversation_index(db, model)
        await cls._mark_award_sent(db, updated)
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
    ) -> dict[str, Any]:
        await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        uploaded = await ProcurementAiAdapter.upload_session_file(
            external_session_id=conversation_id,
            filename=filename,
            content=content,
            content_type=content_type,
            purpose='source',
        )
        await cls._mark_system_preview(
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
    ) -> PurchaseSupplierAiConversationModel:
        conversation = await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        order_id = payload.order_id or conversation.external_order_id
        if not order_id:
            raise ServiceException(message='缺少外部报价订单ID，无法确认报价草稿')
        external_order = await ProcurementAiAdapter.confirm_quote_draft(order_id=order_id, confirmed=payload.confirmed)
        model = cls._map_external_order(external_order, cls._model_context(conversation))
        updated = await cls._upsert_conversation_index(db, model)
        await cls._mark_system_preview(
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
    ) -> PurchaseSupplierAiConversationModel:
        conversation = await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        if not conversation.external_order_id:
            raise ServiceException(message='当前会话缺少外部订单ID，无法确认接单')
        if payload.accepted is False and not (payload.reason or '').strip():
            raise ServiceException(message='拒绝接单必须填写原因')

        external_order = await ProcurementAiAdapter.confirm_supplier_order(
            order_id=conversation.external_order_id,
            accepted=payload.accepted,
            reason=payload.reason,
        )
        model = cls._map_external_order(external_order, cls._model_context(conversation))
        updated = await cls._upsert_conversation_index(db, model)
        updated = await cls._sync_decision_order_after_supplier_confirm(
            db,
            external_order=external_order,
            conversation=updated,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        await cls._sync_local_order_confirm_from_conversation(
            db,
            updated,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        return updated

    @classmethod
    async def _sync_decision_order_after_supplier_confirm(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        conversation: PurchaseSupplierAiConversationModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> PurchaseSupplierAiConversationModel:
        return await PurchaseSupplierAiDecisionSyncService._sync_decision_order_after_supplier_confirm(
            db,
            external_order=external_order,
            conversation=conversation,
            operator_id=operator_id,
            operator_name=operator_name,
            conversation_service=cls,
        )

    @classmethod
    async def confirm_buyer_order_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        operator_id: int,
        operator_name: str | None,
    ) -> ProcurementAiBuyerConfirmResultModel:
        conversation = await cls.detail_services(db, conversation_id)
        if conversation.status != 'quote_submitted':
            raise ServiceException(message='只有供应商提交正式报价后，采购方才能确认下单')
        if not conversation.group_id:
            raise ServiceException(message='当前会话缺少采购决策分组ID，无法生成采购订单')
        if not conversation.supplier_id:
            raise ServiceException(message='当前会话缺少供应商ID，无法生成采购订单')
        if not conversation.external_order_id:
            raise ServiceException(message='当前会话缺少外部报价订单ID，无法生成采购订单')

        external_order = await ProcurementAiAdapter.get_order(
            order_id=conversation.external_order_id,
            supplier_code=conversation.supplier_code,
            external_inquiry_id=conversation.external_inquiry_id,
        )
        quote_artifact = await cls._latest_quote_artifact(conversation.external_session_id or conversation_id, conversation.external_order_id)
        latest_quote = external_order.get('latest_quote') if isinstance(external_order.get('latest_quote'), dict) else {}
        total_amount = cls._number(
            quote_artifact.get('totalAmount') if quote_artifact else latest_quote.get('total_amount'),
            default=0,
        )
        if total_amount <= 0:
            raise ServiceException(message='外部报价缺少有效总价，无法生成采购订单')

        group = await cls._get_group(db, int(conversation.group_id))
        await cls._sync_quote_artifact_to_group_details(db, int(conversation.group_id), quote_artifact)
        normalized_status = (getattr(group, 'group_status', None) or '').strip()
        if normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            updated = await cls._mark_order_created(
                db,
                conversation,
                order_id=int(getattr(group, 'order_id')) if getattr(group, 'order_id', None) is not None else None,
                order_no=getattr(group, 'order_no', None),
            )
            await cls._mark_other_group_conversations_not_awarded(
                db,
                group_id=conversation.group_id,
                selected_supplier_id=conversation.supplier_id,
            )
            return ProcurementAiBuyerConfirmResultModel(
                conversation=updated,
                order_id=updated.order_id,
                order_no=updated.order_no,
            )

        if normalized_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=int(conversation.group_id),
                payload=PurchaseDecisionConfirmModel(
                    supplier_id=int(conversation.supplier_id),
                    delivery_date=getattr(group, 'delivery_date', None)
                    or cls._parse_datetime(external_order.get('delivery_due_at') or external_order.get('deliveryDueAt'))
                    or datetime.now(),
                    pricing_mode=getattr(group, 'pricing_mode', None) or 'quote_excel',
                    suggested_price=total_amount,
                    final_confirmed_price=total_amount,
                    pricing_remark='AI报价表确认下单',
                ),
                operator_id=operator_id,
                operator_name=operator_name,
            )

        order_result = await PurchaseDecisionService.create_purchase_order_from_group_services(
            db,
            group_id=int(conversation.group_id),
            operator_id=operator_id,
            operator_name=operator_name,
        )
        first_order = order_result.orders[0] if getattr(order_result, 'orders', None) else None
        order_id = int(getattr(first_order, 'order_id')) if first_order and getattr(first_order, 'order_id', None) else None
        order_no = getattr(first_order, 'order_no', None) if first_order else None
        updated = await cls._mark_order_created(db, conversation, order_id=order_id, order_no=order_no)
        await cls._mark_other_group_conversations_not_awarded(
            db,
            group_id=conversation.group_id,
            selected_supplier_id=conversation.supplier_id,
        )
        await ProcurementAiAdapter.send_message(
            external_session_id=conversation_id,
            external_order_id=conversation.external_order_id,
            sender={'userId': operator_id, 'userName': operator_name, 'role': 'buyer'},
            content=f'采购方已确认下单，采购订单{(" " + order_no) if order_no else ""}已生成。',
            attachments=[],
        )
        await cls._mark_system_preview(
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
    ) -> PurchaseSupplierAiConversationModel:
        conversation = await cls.detail_services(db, conversation_id)
        if conversation.status == 'buyer_rejected':
            return conversation
        content = '采购方已拒绝本次报价，本次会话结束。'
        clean_reason = (reason or '').strip()
        if clean_reason:
            content = f'{content}拒绝原因：{clean_reason}'
        await ProcurementAiAdapter.send_message(
            external_session_id=conversation_id,
            external_order_id=conversation.external_order_id,
            sender={'userId': operator_id, 'userName': operator_name, 'role': 'buyer'},
            content=content,
            attachments=[],
        )
        if conversation.group_id and conversation.supplier_id:
            await db.execute(
                update(PurchaseRequestGroupSupplierCandidate)
                .where(
                    PurchaseRequestGroupSupplierCandidate.split_group_id == int(conversation.group_id),
                    PurchaseRequestGroupSupplierCandidate.partner_id == int(conversation.supplier_id),
                )
                .values(status='rejected', updated_by=operator_id, updated_at=datetime.now())
            )
        row = await cls._get_index_by_session(db, conversation_id)
        if row is not None:
            row.status = 'buyer_rejected'
            row.last_message_preview = content
            row.last_message_at = datetime.now()
            row.unread_count_supplier = int(row.unread_count_supplier or 0) + 1
            row.updated_at = datetime.now()
            await db.flush()
            return cls._index_to_model(row, fallback=conversation)
        conversation.status = 'buyer_rejected'
        return await cls._upsert_conversation_index(db, conversation)

    @classmethod
    async def _resolve_locked_group_conversation(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        *,
        operator_id: int | None,
    ) -> PurchaseSupplierAiConversationModel | None:
        if not payload.group_id or not payload.supplier_id:
            return None
        group = await cls._get_group(db, int(payload.group_id))
        group_status = (getattr(group, 'group_status', None) or '').strip()
        if group_status not in {
            PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
        }:
            return None

        supplier_id = int(payload.supplier_id)
        selected_supplier_id = int(getattr(group, 'supplier_id', None) or 0)
        if selected_supplier_id and supplier_id == selected_supplier_id:
            if group_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
                return await cls.resolve_services(
                    db,
                    PurchaseSupplierAiConversationResolveModel(
                        biz_stage='order',
                        order_id=int(group.order_id),
                        supplier_id=supplier_id,
                    ),
                    operator_id=operator_id,
                )
            existing_selected = await cls._get_index_by_group_supplier(db, int(group.id), supplier_id)
            if existing_selected is not None:
                return await cls._refresh_external_model(db, cls._index_to_model(existing_selected))
            return None

        existing = await cls._get_index_by_group_supplier(db, int(group.id), supplier_id)
        if existing is not None:
            return await cls._refresh_external_model(db, cls._index_to_model(existing))
        raise ServiceException(message='该采购分组已确认或已生成订单，不再向其他供应商发起询价')

    @classmethod
    async def _build_context(
        cls, db: AsyncSession, payload: PurchaseSupplierAiConversationResolveModel, stage: str
    ) -> dict[str, Any]:
        if stage == 'order':
            if not payload.order_id:
                raise ServiceException(message='订单会话缺少采购订单ID')
            order = await cls._get_order(db, payload.order_id)
            supplier_id = int(payload.supplier_id or order.partner_id or 0)
            if not supplier_id:
                raise ServiceException(message='采购订单未绑定供应商')
            if int(order.partner_id or 0) != supplier_id:
                raise ServiceException(message='供应商与采购订单不匹配')
            partner = await cls._get_partner(db, supplier_id)
            source_group = await cls._get_group_by_order_id(db, int(order.id))
            if source_group and int(source_group.supplier_id or 0) == supplier_id:
                group_items = await cls._build_group_items(db, int(source_group.id))
                return {
                    'biz_stage': 'order',
                    'group_id': int(source_group.id),
                    'group_no': source_group.group_no,
                    'order_id': int(order.id),
                    'order_no': order.order_no,
                    'supplier_id': int(partner.id),
                    'supplier_code': partner.partner_code,
                    'supplier_name': order.partner_name or partner.partner_name,
                    'partner': partner,
                    'external_inquiry_id': source_group.group_no,
                    'request_key': f'{source_group.group_no}-{partner.partner_code}',
                    'category': source_group.category_name or partner.category_name or 'hardware',
                    'contact_phone': partner.contact_phone,
                    'delivery_due_at': source_group.delivery_date or order.expected_date,
                    'items': group_items or await cls._build_order_items(db, int(order.id)),
                }
            return {
                'biz_stage': 'order',
                'order_id': int(order.id),
                'order_no': order.order_no,
                'supplier_id': int(partner.id),
                'supplier_code': partner.partner_code,
                'supplier_name': order.partner_name or partner.partner_name,
                'partner': partner,
                'external_inquiry_id': order.order_no,
                'request_key': f'{order.order_no}-{partner.partner_code}',
                'category': partner.category_name or 'hardware',
                'contact_phone': partner.contact_phone,
                'delivery_due_at': order.expected_date,
                'items': await cls._build_order_items(db, int(order.id)),
            }

        if not payload.group_id:
            raise ServiceException(message='决策会话缺少拆单组ID')
        if not payload.supplier_id:
            raise ServiceException(message='决策会话缺少供应商ID')
        group = await cls._get_group(db, payload.group_id)
        supplier_id = int(payload.supplier_id)
        await cls._assert_group_supplier(db, int(group.id), supplier_id)
        partner = await cls._get_partner(db, supplier_id)
        items = (
            await cls._build_group_priced_items(db, group, supplier_id)
            if stage == 'direct_order'
            else await cls._build_group_items(db, int(group.id))
        )
        return {
            'biz_stage': stage if stage == 'direct_order' else 'decision',
            'group_id': int(group.id),
            'group_no': group.group_no,
            'order_id': int(group.order_id) if group.order_id else None,
            'order_no': group.order_no,
            'supplier_id': int(partner.id),
            'supplier_code': partner.partner_code,
            'supplier_name': partner.partner_name,
            'partner': partner,
            'external_inquiry_id': group.group_no,
            'request_key': f'{group.group_no}-{partner.partner_code}-direct'
            if stage == 'direct_order'
            else f'{group.group_no}-{partner.partner_code}',
            'category': group.category_name or partner.category_name or 'hardware',
            'contact_phone': partner.contact_phone,
            'delivery_due_at': group.delivery_date,
            'items': items,
        }

    @classmethod
    def _normalize_external_status(cls, value: Any) -> str:
        return PurchaseSupplierAiDecisionSyncService._normalize_external_status(value)

    @classmethod
    def _external_order_id(cls, external_order: dict[str, Any]) -> str | None:
        return PurchaseSupplierAiDecisionSyncService._external_order_id(
            external_order,
            conversation_service=cls,
        )

    @classmethod
    def _external_group_no(
        cls,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
    ) -> str | None:
        return PurchaseSupplierAiDecisionSyncService._external_group_no(
            external_order,
            fallback_model,
            conversation_service=cls,
        )

    @classmethod
    async def _get_partner_by_code(cls, db: AsyncSession, supplier_code: str | None) -> Partner | None:
        return await PurchaseSupplierAiDecisionSyncService._get_partner_by_code(db, supplier_code)

    @classmethod
    async def _get_group_by_no(cls, db: AsyncSession, group_no: str | None) -> PurchaseRequestSplitGroup | None:
        return await PurchaseSupplierAiDecisionSyncService._get_group_by_no(db, group_no)

    @classmethod
    async def _get_index_for_decision_sync(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
        group_id: int | None,
        supplier_id: int | None,
    ) -> PurchaseSupplierAiConversationIndex | None:
        return await PurchaseSupplierAiConversationIndexService._get_index_for_decision_sync(
            db,
            external_order=external_order,
            fallback_model=fallback_model,
            group_id=group_id,
            supplier_id=supplier_id,
            conversation_service=cls,
        )

    @classmethod
    async def _external_total_amount(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier_id: int,
    ) -> float:
        return await PurchaseSupplierAiDecisionSyncService._external_total_amount(
            db,
            external_order=external_order,
            group=group,
            supplier_id=supplier_id,
            conversation_service=cls,
        )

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
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._update_decision_sync_index(
            db,
            row=row,
            external_order=external_order,
            status=status,
            group=group,
            supplier=supplier,
            order_id=order_id,
            order_no=order_no,
            preview=preview,
            conversation_service=cls,
        )

    @classmethod
    async def _sync_decision_rejected(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier: Partner,
        index_row: PurchaseSupplierAiConversationIndex | None,
        operator_id: int | None,
    ) -> ProcurementAiDecisionSyncResultModel:
        return await PurchaseSupplierAiDecisionSyncService._sync_decision_rejected(
            db,
            external_order=external_order,
            group=group,
            supplier=supplier,
            index_row=index_row,
            operator_id=operator_id,
            conversation_service=cls,
        )

    @classmethod
    async def _sync_decision_accepted(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier: Partner,
        index_row: PurchaseSupplierAiConversationIndex | None,
        operator_id: int | None,
        operator_name: str | None,
    ) -> ProcurementAiDecisionSyncResultModel:
        return await PurchaseSupplierAiDecisionSyncService._sync_decision_accepted(
            db,
            external_order=external_order,
            group=group,
            supplier=supplier,
            index_row=index_row,
            operator_id=operator_id,
            operator_name=operator_name,
            conversation_service=cls,
        )

    @classmethod
    async def _sync_decision_order_from_external_payload(
        cls,
        db: AsyncSession,
        external_order: dict[str, Any],
        *,
        fallback_model: PurchaseSupplierAiConversationModel | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> ProcurementAiDecisionSyncResultModel:
        return await PurchaseSupplierAiDecisionSyncService._sync_decision_order_from_external_payload(
            db,
            external_order,
            fallback_model=fallback_model,
            operator_id=operator_id,
            operator_name=operator_name,
            conversation_service=cls,
        )
    @classmethod
    async def _latest_quote_artifact(cls, conversation_id: str, external_order_id: str | None) -> dict[str, Any] | None:
        messages = await ProcurementAiAdapter.list_messages(conversation_id)
        for message in reversed(messages):
            artifact = message.ui_artifact if isinstance(message.ui_artifact, dict) else None
            if not artifact:
                continue
            if artifact.get('type') != 'quote_table':
                continue
            if external_order_id and str(artifact.get('orderId') or '') != str(external_order_id):
                continue
            return artifact
        return None

    @classmethod
    async def _sync_quote_artifact_to_group_details(
        cls,
        db: AsyncSession,
        group_id: int,
        quote_artifact: dict[str, Any] | None,
    ) -> None:
        items = quote_artifact.get('items') if isinstance(quote_artifact, dict) else None
        if not isinstance(items, list):
            return
        result = await db.execute(
            select(PurchaseRequestSplitGroupDetail)
            .where(PurchaseRequestSplitGroupDetail.group_id == int(group_id))
            .order_by(PurchaseRequestSplitGroupDetail.sorted_no.asc(), PurchaseRequestSplitGroupDetail.id.asc())
        )
        details = list(result.scalars().all())
        detail_by_line = {str(index + 1): detail for index, detail in enumerate(details)}
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            detail = detail_by_line.get(str(item.get('lineNo') or index + 1))
            if detail is None:
                continue
            unit_price = item.get('unitPrice')
            total_amount = item.get('totalAmount')
            if unit_price is not None:
                detail.unit_price = cls._number(unit_price, default=0)
            if total_amount is not None:
                detail.total_price = cls._number(total_amount, default=0)
        await db.flush()

    @classmethod
    async def _mark_order_created(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        order_id: int | None,
        order_no: str | None,
    ) -> PurchaseSupplierAiConversationModel:
        return await PurchaseSupplierAiConversationIndexService._mark_order_created(
            db,
            conversation,
            order_id=order_id,
            order_no=order_no,
            conversation_service=cls,
        )

    @classmethod
    async def _mark_other_group_conversations_not_awarded(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        selected_supplier_id: int | None,
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._mark_other_group_conversations_not_awarded(
            db,
            group_id=group_id,
            selected_supplier_id=selected_supplier_id,
            conversation_service=cls,
        )

    @classmethod
    async def _mark_order_conversation_terminal(
        cls,
        db: AsyncSession,
        order_id: int,
        supplier_id: int,
        status: str,
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._mark_order_conversation_terminal(
            db,
            order_id,
            supplier_id,
            status,
        )

    @classmethod
    async def _list_supplier_index_rows(
        cls,
        db: AsyncSession,
        supplier_id: int,
    ) -> list[PurchaseSupplierAiConversationIndex]:
        return await PurchaseSupplierAiConversationIndexService._list_supplier_index_rows(db, supplier_id)

    @classmethod
    async def _get_index_by_group_supplier(
        cls,
        db: AsyncSession,
        group_id: int,
        supplier_id: int,
    ) -> PurchaseSupplierAiConversationIndex | None:
        return await PurchaseSupplierAiConversationIndexService._get_index_by_group_supplier(db, group_id, supplier_id)

    @classmethod
    async def _sync_local_order_confirm_from_conversation(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        sync_tracker: dict[str, list[int]] | None = None,
    ) -> None:
        if conversation.status not in {'order_accepted', 'order_rejected'}:
            return
        if not conversation.order_id or not conversation.supplier_id:
            return

        try:
            order = await cls._get_order(db, int(conversation.order_id))
        except ServiceException:
            return
        if int(order.partner_id or 0) != int(conversation.supplier_id):
            return

        confirm_user_name = operator_name or 'AI会话同步'
        current_status = int(order.supplier_confirm_status or 0)
        if conversation.status == 'order_accepted':
            if current_status == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED:
                return
            try:
                await PurchaseSupplierDeliveryService._accept_supplier_order_no_commit(
                    db,
                    int(order.id),
                    int(conversation.supplier_id),
                    SupplierOrderConfirmModel(remark='AI会话确认接单'),
                    operator_id,
                    confirm_user_name,
                )
            except ValueError as exc:
                raise ServiceException(message=str(exc)) from exc
            cls._append_unique(sync_tracker, 'accepted_order_ids', int(order.id))
            return

        if current_status == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_REJECTED:
            return
        try:
            await PurchaseSupplierDeliveryService._reject_supplier_order_no_commit(
                db,
                int(order.id),
                int(conversation.supplier_id),
                SupplierOrderConfirmModel(remark='供应商通过AI会话拒绝接单'),
                operator_id,
                confirm_user_name,
            )
        except ValueError as exc:
            raise ServiceException(message=str(exc)) from exc
        cls._append_unique(sync_tracker, 'rejected_order_ids', int(order.id))

    @classmethod
    def _append_unique(cls, tracker: dict[str, list[int]] | None, key: str, value: int) -> None:
        if tracker is None:
            return
        bucket = tracker.setdefault(key, [])
        if value not in bucket:
            bucket.append(value)

    @classmethod
    async def _mark_system_preview(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        preview: str,
        unread_target: str | None = None,
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._mark_system_preview(
            db,
            conversation_id,
            preview=preview,
            unread_target=unread_target,
            conversation_service=cls,
        )

    @classmethod
    async def _build_order_items(cls, db: AsyncSession, order_id: int) -> list[dict[str, Any]]:
        result = await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == int(order_id)))
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': cls._number(detail.quantity, default=1),
                'unit': detail.unit or '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def _build_group_items(cls, db: AsyncSession, group_id: int) -> list[dict[str, Any]]:
        result = await db.execute(
            select(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id == int(group_id))
        )
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': cls._number(detail.group_quantity, default=1),
                'unit': '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def _build_group_priced_items(
        cls, db: AsyncSession, group: PurchaseRequestSplitGroup, supplier_id: int
    ) -> list[dict[str, Any]]:
        result = await db.execute(
            select(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id == int(group.id))
        )
        details = result.scalars().all()
        pricing_payload = await PurchaseDecisionService._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        priced_rows = pricing_payload.get('detail_rows', [])
        if not priced_rows or any(item.get('unit_price') is None for item in priced_rows):
            raise ServiceException(message='该供应商当前没有完整价格，请先走询价流程')
        return [
            {
                'lineNo': str(index + 1),
                'partName': item.get('material_name') or item.get('part_name') or item.get('material_no') or f'物料{index + 1}',
                'spec': item.get('specification') or item.get('material_mark') or '',
                'quantity': cls._number(item.get('group_quantity'), default=1),
                'unit': '件',
                'unitPrice': cls._number(item.get('unit_price'), default=0),
                'totalAmount': cls._number(item.get('total_price'), default=0),
                'weight': cls._number(item.get('split_weight'), default=0),
                'steelBaseAmount': item.get('steel_base_amount'),
                'steelLongFeeAmount': item.get('steel_long_fee_amount'),
            }
            for index, item in enumerate(priced_rows)
        ]

    @classmethod
    def _map_external_order(
        cls, external_order: dict[str, Any], context: dict[str, Any] | None = None
    ) -> PurchaseSupplierAiConversationModel:
        context = context or {}
        session_id = cls._value(external_order, 'session_id', 'sessionId')
        supplier_code = cls._value(external_order, 'supplier_code', 'supplierCode') or context.get('supplier_code')
        external_inquiry_id = cls._value(external_order, 'external_inquiry_id', 'externalInquiryId') or context.get(
            'external_inquiry_id'
        )
        return PurchaseSupplierAiConversationModel(
            id=str(session_id) if session_id else None,
            biz_stage=context.get('biz_stage') or 'order',
            group_id=context.get('group_id'),
            group_no=context.get('group_no') if context.get('biz_stage') in {'decision', 'direct_order'} else None,
            order_id=context.get('order_id'),
            order_no=context.get('order_no') or external_inquiry_id,
            supplier_id=context.get('supplier_id'),
            supplier_code=supplier_code,
            supplier_name=cls._value(external_order, 'supplier_name', 'supplierName') or context.get('supplier_name'),
            external_provider=ProcurementAiAdapter.PROVIDER,
            external_session_id=str(session_id) if session_id else None,
            external_order_id=str(cls._value(external_order, 'id')) if cls._value(external_order, 'id') else None,
            external_inquiry_id=external_inquiry_id,
            request_key=cls._value(external_order, 'request_key', 'requestKey'),
            status=cls._value(external_order, 'status') or 'unknown',
            created_at=cls._parse_datetime(cls._value(external_order, 'created_at', 'createdAt')),
            updated_at=cls._parse_datetime(cls._value(external_order, 'updated_at', 'updatedAt')),
        )

    @classmethod
    async def _get_index_by_session(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        supplier_id: int | None = None,
    ) -> PurchaseSupplierAiConversationIndex | None:
        return await PurchaseSupplierAiConversationIndexService._get_index_by_session(
            db,
            conversation_id,
            supplier_id=supplier_id,
        )

    @classmethod
    async def _get_index_for_model(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
    ) -> PurchaseSupplierAiConversationIndex | None:
        return await PurchaseSupplierAiConversationIndexService._get_index_for_model(db, model)

    @classmethod
    async def _upsert_conversation_index(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
    ) -> PurchaseSupplierAiConversationModel:
        return await PurchaseSupplierAiConversationIndexService._upsert_conversation_index(
            db,
            model,
            conversation_service=cls,
        )

    @classmethod
    async def _list_index_models(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None,
        context: dict[str, Any],
    ) -> list[PurchaseSupplierAiConversationModel]:
        return await PurchaseSupplierAiConversationIndexService._list_index_models(
            db,
            query_object,
            supplier_id=supplier_id,
            context=context,
            conversation_service=cls,
        )

    @classmethod
    async def _refresh_external_model(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        sync_tracker: dict[str, list[int]] | None = None,
    ) -> PurchaseSupplierAiConversationModel:
        if model.status in cls.HARD_TERMINAL_STATUSES:
            return model
        if not model.external_session_id:
            return model
        rows = await ProcurementAiAdapter.list_orders(
            supplier_code=model.supplier_code,
            external_inquiry_id=model.external_inquiry_id,
        )
        for row in rows:
            session_id = str(cls._value(row, 'session_id', 'sessionId') or '')
            order_id = str(cls._value(row, 'id') or '')
            if session_id == str(model.external_session_id) or (
                model.external_order_id and order_id == str(model.external_order_id)
            ):
                refreshed = cls._map_external_order(row, cls._model_context(model))
                updated = await cls._upsert_conversation_index(db, refreshed)
                try:
                    await cls._sync_decision_order_from_external_payload(
                        db,
                        row,
                        fallback_model=updated,
                        operator_id=operator_id,
                        operator_name=operator_name,
                    )
                    refreshed_index = await cls._get_index_by_session(db, updated.external_session_id or '')
                    if refreshed_index is not None:
                        updated = cls._index_to_model(refreshed_index, fallback=updated)
                except Exception as exc:
                    logger.warning(
                        '采购 AI 决策接单状态同步失败: session={} order={} error={}',
                        updated.external_session_id,
                        updated.external_order_id,
                        exc,
                    )
                await cls._sync_local_order_confirm_from_conversation(
                    db,
                    updated,
                    operator_id=operator_id,
                    operator_name=operator_name,
                    sync_tracker=sync_tracker,
                )
                return updated
        return model

    @classmethod
    async def _clear_unread(cls, db: AsyncSession, conversation_id: str, *, target: str) -> None:
        return await PurchaseSupplierAiConversationIndexService._clear_unread(
            db,
            conversation_id,
            target=target,
            conversation_service=cls,
        )

    @classmethod
    async def _mark_message_sent(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        preview: str,
        sender_role: str,
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._mark_message_sent(
            db,
            conversation,
            preview=preview,
            sender_role=sender_role,
            conversation_service=cls,
        )

    @classmethod
    async def _mark_award_sent(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
    ) -> None:
        return await PurchaseSupplierAiConversationIndexService._mark_award_sent(
            db,
            conversation,
            conversation_service=cls,
        )

    @classmethod
    def _index_to_model(
        cls,
        row: PurchaseSupplierAiConversationIndex,
        *,
        context: dict[str, Any] | None = None,
        fallback: PurchaseSupplierAiConversationModel | None = None,
    ) -> PurchaseSupplierAiConversationModel:
        return PurchaseSupplierAiConversationIndexService._index_to_model(
            row,
            context=context,
            fallback=fallback,
        )

    @classmethod
    def _page_models(
        cls,
        models: list[PurchaseSupplierAiConversationModel],
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        is_page: bool,
    ) -> PageModel[PurchaseSupplierAiConversationModel] | list[PurchaseSupplierAiConversationModel]:
        return PurchaseSupplierAiConversationIndexService._page_models(
            models,
            query_object,
            is_page=is_page,
        )

    @classmethod
    def _filter_models(
        cls,
        models: list[PurchaseSupplierAiConversationModel],
        query_object: PurchaseSupplierAiConversationPageQueryModel,
    ) -> list[PurchaseSupplierAiConversationModel]:
        return PurchaseSupplierAiConversationIndexService._filter_models(models, query_object)

    @classmethod
    def _model_context(cls, model: PurchaseSupplierAiConversationModel) -> dict[str, Any]:
        return PurchaseSupplierAiConversationIndexService._model_context(model)

    @classmethod
    def _value(cls, payload: Any, *keys: str) -> Any:
        for key in keys:
            if isinstance(payload, dict) and key in payload:
                return payload.get(key)
            if hasattr(payload, key):
                return getattr(payload, key)
        return None

    @classmethod
    def _number(cls, value: Any, *, default: float) -> float:
        if value is None:
            return default
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def _parse_datetime(cls, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        try:
            return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError:
            return None
