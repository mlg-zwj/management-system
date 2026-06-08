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
        result = await db.execute(
            select(SysUser)
            .where(
                SysUser.partner_id == int(supplier_id),
                SysUser.status == '0',
                SysUser.del_flag == '0',
            )
            .order_by(SysUser.user_id)
        )
        return result.scalars().first()

    @classmethod
    async def _get_active_role_by_keys(cls, db: AsyncSession, role_keys: list[str]) -> SysRole | None:
        result = await db.execute(
            select(SysRole)
            .where(
                SysRole.role_key.in_(role_keys),
                SysRole.status == '0',
                SysRole.del_flag == '0',
            )
            .order_by(SysRole.role_sort, SysRole.role_id)
        )
        return result.scalars().first()

    @classmethod
    async def _resolve_supplier_role(cls, db: AsyncSession) -> SysRole:
        role = await cls._get_active_role_by_keys(db, ['supplier', 'entrust_supplier_user'])
        if role is None:
            role = await RoleDao.get_role_by_id(db, cls.DEFAULT_SUPPLIER_ROLE_ID)
        if role is None:
            raise ServiceException(message='Supplier role not found; cannot auto-create supplier user')
        return role

    @classmethod
    async def _resolve_supplier_dept_id(cls, db: AsyncSession) -> int | None:
        dept = await DeptDao.get_first_active_dept_by_keywords(db, ['物料供应商', '外协加工商', '供应商'])
        if dept is None:
            dept = await DeptDao.get_dept_detail_by_id(db, cls.DEFAULT_SUPPLIER_DEPT_ID)
        if dept is None:
            dept = await DeptDao.get_first_active_dept(db)
        return int(dept.dept_id) if dept is not None and getattr(dept, 'dept_id', None) is not None else None

    @staticmethod
    def _supplier_user_base_name(partner: Partner) -> str:
        raw_code = str(getattr(partner, 'partner_code', None) or getattr(partner, 'id', '') or '').lower()
        normalized_code = re.sub(r'[^a-z0-9]+', '_', raw_code).strip('_') or str(getattr(partner, 'id', 'supplier'))
        return f'gys_{normalized_code}'[:30]

    @classmethod
    async def _resolve_unique_supplier_user_name(cls, db: AsyncSession, partner: Partner) -> str:
        base_name = cls._supplier_user_base_name(partner)
        existing = await UserDao.get_user_by_info(db, UserModel(userName=base_name))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return base_name

        suffix = f'_{int(partner.id)}'
        prefix = base_name[: 30 - len(suffix)]
        candidate = f'{prefix}{suffix}'
        existing = await UserDao.get_user_by_info(db, UserModel(userName=candidate))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return candidate

        raise ServiceException(message='Auto-create supplier user failed: login account already exists')

    @classmethod
    async def _ensure_supplier_user(cls, db: AsyncSession, partner: Partner, *, operator_id: int | None) -> SysUser:
        existing_user = await cls._get_active_supplier_user(db, int(partner.id))
        if existing_user is not None:
            return existing_user

        now = datetime.now()
        role = await cls._resolve_supplier_role(db)
        user_name = await cls._resolve_unique_supplier_user_name(db, partner)
        dept_id = await cls._resolve_supplier_dept_id(db)
        supplier_name = partner.partner_name or partner.partner_code or f'Supplier{partner.id}'
        contact_name = partner.contact_name or f'{supplier_name} contact'
        nick_name = str(contact_name)[:30]
        phone = str(partner.contact_phone or '')[:11] or None
        created_by = str(operator_id or 'admin')

        user = await UserDao.add_user_dao(
            db,
            UserModel(
                deptId=dept_id,
                userName=user_name,
                nickName=nick_name,
                partnerId=int(partner.id),
                partnerName=supplier_name,
                userType='00',
                phonenumber=phone,
                sex='0',
                avatar='',
                password=PwdUtil.get_password_hash(cls.DEFAULT_SUPPLIER_PASSWORD),
                status='0',
                delFlag='0',
                pwdUpdateDate=now,
                createBy=created_by,
                createTime=now,
                updateBy=created_by,
                updateTime=now,
                remark='Auto-created for supplier chat, initial password 123456',
            ),
        )
        await UserDao.add_user_role_dao(db, UserRoleModel(userId=user.user_id, roleId=role.role_id))
        return user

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
        status = cls._normalize_external_status(payload.status or payload.event_type)
        external_order = {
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
        return await cls._sync_decision_order_from_external_payload(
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
    ) -> list[ProcurementAiDecisionSyncResultModel]:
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
        sync_results: list[ProcurementAiDecisionSyncResultModel] = []
        for row in result.scalars().all():
            if not row.supplier_code or not row.external_inquiry_id:
                continue
            try:
                external_rows = await ProcurementAiAdapter.list_orders(
                    supplier_code=row.supplier_code,
                    external_inquiry_id=row.external_inquiry_id,
                )
                model = cls._index_to_model(row)
                for external_order in external_rows:
                    session_id = str(cls._value(external_order, 'session_id', 'sessionId') or '')
                    order_id = str(cls._value(external_order, 'id') or '')
                    if session_id != str(row.external_session_id) and (
                        not row.external_order_id or order_id != str(row.external_order_id)
                    ):
                        continue
                    sync_result = await cls._sync_decision_order_from_external_payload(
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
        stage = str(conversation.biz_stage or '').strip()
        if stage not in {'decision', 'direct_order'}:
            return conversation

        status = cls._normalize_external_status(
            cls._value(external_order, 'status', 'eventType', 'event_type') or conversation.status
        )
        if status not in {'order_accepted', 'order_rejected'}:
            return conversation

        sync_payload = dict(external_order or {})
        sync_payload.setdefault('status', status)
        if conversation.external_order_id:
            sync_payload.setdefault('id', conversation.external_order_id)
            sync_payload.setdefault('orderId', conversation.external_order_id)
            sync_payload.setdefault('externalOrderId', conversation.external_order_id)
        if conversation.external_inquiry_id or conversation.group_no:
            group_no = conversation.external_inquiry_id or conversation.group_no
            sync_payload.setdefault('external_inquiry_id', group_no)
            sync_payload.setdefault('externalInquiryId', group_no)
        if conversation.request_key:
            sync_payload.setdefault('request_key', conversation.request_key)
            sync_payload.setdefault('requestKey', conversation.request_key)
        if conversation.supplier_code:
            sync_payload.setdefault('supplier_code', conversation.supplier_code)
            sync_payload.setdefault('supplierCode', conversation.supplier_code)
        if conversation.supplier_name:
            sync_payload.setdefault('supplier_name', conversation.supplier_name)
            sync_payload.setdefault('supplierName', conversation.supplier_name)

        try:
            sync_result = await cls._sync_decision_order_from_external_payload(
                db,
                sync_payload,
                fallback_model=conversation,
                operator_id=operator_id,
                operator_name=operator_name,
            )
            logger.info(
                'Purchase AI supplier confirm sync completed: group={} supplier={} external_order={} status={} synced={} order={}',
                sync_result.group_no or conversation.group_no,
                conversation.supplier_code,
                conversation.external_order_id,
                sync_result.external_status,
                sync_result.synced,
                sync_result.order_no,
            )
        except Exception as exc:
            logger.warning(
                'Purchase AI supplier confirm sync failed: group={} supplier={} external_order={} status={} error={}',
                conversation.group_no or conversation.external_inquiry_id,
                conversation.supplier_code,
                conversation.external_order_id,
                status,
                exc,
            )
            if conversation.external_session_id:
                await cls._mark_system_preview(
                    db,
                    conversation.external_session_id,
                    preview='供应商已通过 AI 会话确认接单，本地采购决策自动同步失败，请在采购决策页手动确认或检查日志',
                    unread_target='buyer',
                )
            return conversation

        row = await cls._get_index_by_session(db, conversation.external_session_id or '')
        if row is None:
            return conversation
        return cls._index_to_model(row, fallback=conversation)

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
        status = str(value or '').strip()
        event_map = {
            'order_accepted': 'order_accepted',
            'order_rejected': 'order_rejected',
            'procurement.order_accepted': 'order_accepted',
            'procurement.order_rejected': 'order_rejected',
        }
        return event_map.get(status, status)

    @classmethod
    def _external_order_id(cls, external_order: dict[str, Any]) -> str | None:
        value = cls._value(external_order, 'id', 'orderId', 'order_id', 'externalOrderId', 'external_order_id')
        return str(value) if value else None

    @classmethod
    def _external_group_no(
        cls,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
    ) -> str | None:
        group_no = (
            cls._value(external_order, 'external_inquiry_id', 'externalInquiryId')
            or (fallback_model.external_inquiry_id if fallback_model else None)
            or (fallback_model.group_no if fallback_model else None)
        )
        if group_no:
            return str(group_no)
        request_key = str(cls._value(external_order, 'request_key', 'requestKey') or '')
        match = re.search(r'(PG\d+)', request_key)
        return match.group(1) if match else None

    @classmethod
    async def _get_partner_by_code(cls, db: AsyncSession, supplier_code: str | None) -> Partner | None:
        if not supplier_code:
            return None
        result = await db.execute(
            select(Partner).where(
                Partner.partner_code == str(supplier_code),
                Partner.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def _get_group_by_no(cls, db: AsyncSession, group_no: str | None) -> PurchaseRequestSplitGroup | None:
        if not group_no:
            return None
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.group_no == str(group_no),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .order_by(PurchaseRequestSplitGroup.created_at.desc(), PurchaseRequestSplitGroup.id.desc())
        )
        return result.scalars().first()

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
        conditions = []
        if fallback_model and fallback_model.external_session_id:
            conditions.append(PurchaseSupplierAiConversationIndex.external_session_id == fallback_model.external_session_id)
        external_order_id = cls._external_order_id(external_order)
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
    async def _external_total_amount(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier_id: int,
    ) -> float:
        latest_quote = cls._value(external_order, 'latest_quote', 'latestQuote')
        latest_quote = latest_quote if isinstance(latest_quote, dict) else {}
        candidates = [
            cls._value(external_order, 'totalAmount', 'total_amount'),
            latest_quote.get('totalAmount'),
            latest_quote.get('total_amount'),
        ]
        for value in candidates:
            amount = cls._number(value, default=0)
            if amount > 0:
                return amount

        items = cls._value(external_order, 'items') or []
        if isinstance(items, list):
            total = 0.0
            for item in items:
                if not isinstance(item, dict):
                    continue
                line_total = cls._number(item.get('totalAmount') or item.get('total_amount') or item.get('amount'), default=0)
                if line_total <= 0:
                    line_total = cls._number(item.get('unitPrice') or item.get('unit_price'), default=0) * cls._number(
                        item.get('quantity'),
                        default=0,
                    )
                total += line_total
            if total > 0:
                return round(total, 2)

        details = await PurchaseRequestSplitGroupDao.list_group_details(db, int(group.id))
        pricing_payload = await PurchaseDecisionService._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        fallback_total = pricing_payload.get('group_total_amount') if isinstance(pricing_payload, dict) else None
        amount = cls._number(
            fallback_total
            if fallback_total is not None
            else getattr(group, 'final_confirmed_price', None) or getattr(group, 'total_amount', None),
            default=0,
        )
        return round(amount, 2)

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
        if row is None:
            session_id = cls._value(external_order, 'session_id', 'sessionId')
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
        row.external_order_id = cls._external_order_id(external_order) or row.external_order_id
        row.external_inquiry_id = str(getattr(group, 'group_no', None) or row.external_inquiry_id or '')
        row.request_key = cls._value(external_order, 'request_key', 'requestKey') or row.request_key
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
        previous_status = str(getattr(group, 'group_status', None) or '')
        if previous_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            logger.warning(
                '采购 AI 拒单回调晚于本地采购订单生成，忽略回退: group={} supplier={}',
                getattr(group, 'group_no', None),
                getattr(supplier, 'partner_code', None),
            )
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id) if group.order_id else None,
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_rejected',
                message='local order already created; reject callback ignored',
            )

        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=True,
            abnormal_reason='supplier_rejected',
            abnormal_note='AI supplier rejected direct order',
            frozen_flag=False,
        )
        await PurchaseRequestSplitGroupDao.update_group(
            db,
            int(group.id),
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'frozen_flag': flow_fields['frozen_flag'],
                'transfer_from_supplier_id': int(supplier.id),
                'transfer_from_supplier_name': supplier.partner_name,
                'transfer_reason': 'AI supplier rejected direct order',
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.execute(
            update(PurchaseRequestGroupSupplierCandidate)
            .where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(group.id),
                PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier.id),
            )
            .values(status='rejected', updated_by=operator_id, updated_at=datetime.now())
        )
        await cls._update_decision_sync_index(
            db,
            row=index_row,
            external_order=external_order,
            status='order_rejected',
            group=group,
            supplier=supplier,
            order_id=None,
            order_no=None,
            preview='供应商已通过 AI 会话拒绝接单',
        )
        await db.commit()
        return ProcurementAiDecisionSyncResultModel(
            group_id=int(group.id),
            group_no=group.group_no,
            previous_status=previous_status,
            current_status=PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            synced=previous_status != PurchaseStatusRegistry.GROUP_STATUS_RECONFIRM_REQUIRED,
            external_status='order_rejected',
            message='supplier rejected; group requires reconfirm',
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
        previous_status = str(getattr(group, 'group_status', None) or '')
        selected_supplier_id = int(getattr(group, 'supplier_id', 0) or 0)
        if (
            previous_status in {
                PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
                PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
            }
            and selected_supplier_id
            and selected_supplier_id != int(supplier.id)
        ):
            logger.warning(
                '采购 AI 接单供应商与本地已确认供应商不一致，忽略自动下单: group={} accepted_supplier={} selected_supplier={}',
                getattr(group, 'group_no', None),
                getattr(supplier, 'partner_code', None),
                selected_supplier_id,
            )
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id) if group.order_id else None,
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_accepted',
                message='accepted supplier does not match selected local supplier',
            )
        if previous_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
            await cls._update_decision_sync_index(
                db,
                row=index_row,
                external_order=external_order,
                status='order_accepted',
                group=group,
                supplier=supplier,
                order_id=int(group.order_id),
                order_no=group.order_no,
                preview='供应商已通过 AI 会话确认接单',
            )
            await db.commit()
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                order_id=int(group.order_id),
                order_no=group.order_no,
                previous_status=previous_status,
                current_status=previous_status,
                synced=False,
                external_status='order_accepted',
                message='local order already created',
            )

        sync_operator_id = operator_id if operator_id is not None else cls.AI_SYNC_OPERATOR_ID
        sync_operator_name = operator_name or cls.AI_SYNC_OPERATOR_NAME
        total_amount = await cls._external_total_amount(
            db,
            external_order=external_order,
            group=group,
            supplier_id=int(supplier.id),
        )
        if total_amount <= 0:
            raise ServiceException(message='AI接单同步失败：缺少有效最终价格，无法生成采购订单')

        delivery_date = (
            cls._parse_datetime(cls._value(external_order, 'delivery_due_at', 'deliveryDueAt'))
            or getattr(group, 'delivery_date', None)
            or datetime.now()
        )
        if previous_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=int(group.id),
                payload=PurchaseDecisionConfirmModel(
                    supplier_id=int(supplier.id),
                    delivery_date=delivery_date,
                    pricing_mode=getattr(group, 'pricing_mode', None) or 'ai_direct_order',
                    suggested_price=total_amount,
                    final_confirmed_price=total_amount,
                    pricing_remark='AI supplier accepted; auto-created purchase order',
                ),
                operator_id=sync_operator_id,
                operator_name=sync_operator_name,
            )
            group = await cls._get_group(db, int(group.id))

        if getattr(group, 'group_status', None) == PurchaseStatusRegistry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
            order_id = int(group.order_id)
            order_no = group.order_no
        else:
            order_result = await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=int(group.id),
                operator_id=sync_operator_id,
                operator_name=sync_operator_name,
            )
            first_order = order_result.orders[0] if getattr(order_result, 'orders', None) else None
            order_id = int(getattr(first_order, 'order_id')) if first_order and getattr(first_order, 'order_id', None) else None
            order_no = getattr(first_order, 'order_no', None) if first_order else None
            group = await cls._get_group(db, int(group.id))

        await cls._update_decision_sync_index(
            db,
            row=index_row,
            external_order=external_order,
            status='order_accepted',
            group=group,
            supplier=supplier,
            order_id=order_id,
            order_no=order_no,
            preview='供应商已通过 AI 会话确认接单，采购订单已自动生成',
        )
        await cls._mark_other_group_conversations_not_awarded(
            db,
            group_id=int(group.id),
            selected_supplier_id=int(supplier.id),
        )
        await db.commit()
        return ProcurementAiDecisionSyncResultModel(
            group_id=int(group.id),
            group_no=group.group_no,
            order_id=order_id,
            order_no=order_no,
            previous_status=previous_status,
            current_status=str(getattr(group, 'group_status', None) or ''),
            synced=previous_status != str(getattr(group, 'group_status', None) or ''),
            external_status='order_accepted',
            message='supplier accepted; local purchase order created',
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
        status = cls._normalize_external_status(cls._value(external_order, 'status', 'eventType', 'event_type'))
        if status not in {'order_accepted', 'order_rejected'}:
            return ProcurementAiDecisionSyncResultModel(
                external_status=status,
                synced=False,
                message='external status does not require local decision sync',
            )

        group = await cls._get_group(db, int(fallback_model.group_id)) if fallback_model and fallback_model.group_id else None
        group_no = cls._external_group_no(external_order, fallback_model)
        if group is None:
            group = await cls._get_group_by_no(db, group_no)
        if group is None:
            return ProcurementAiDecisionSyncResultModel(
                group_no=group_no,
                external_status=status,
                synced=False,
                message='local split group not found',
            )

        supplier = await cls._get_partner(db, int(fallback_model.supplier_id)) if fallback_model and fallback_model.supplier_id else None
        supplier_code = (
            cls._value(external_order, 'supplier_code', 'supplierCode')
            or (fallback_model.supplier_code if fallback_model else None)
        )
        if supplier is None:
            supplier = await cls._get_partner_by_code(db, supplier_code)
        if supplier is None:
            return ProcurementAiDecisionSyncResultModel(
                group_id=int(group.id),
                group_no=group.group_no,
                external_status=status,
                synced=False,
                message='local supplier not found',
            )

        index_row = await cls._get_index_for_decision_sync(
            db,
            external_order=external_order,
            fallback_model=fallback_model,
            group_id=int(group.id),
            supplier_id=int(supplier.id),
        )
        if status == 'order_rejected':
            return await cls._sync_decision_rejected(
                db,
                external_order=external_order,
                group=group,
                supplier=supplier,
                index_row=index_row,
                operator_id=operator_id,
            )
        return await cls._sync_decision_accepted(
            db,
            external_order=external_order,
            group=group,
            supplier=supplier,
            index_row=index_row,
            operator_id=operator_id,
            operator_name=operator_name,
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
        row = await cls._get_index_by_session(db, conversation.external_session_id or conversation.id or '')
        if row is None:
            row_model = await cls._upsert_conversation_index(db, conversation)
            row = await cls._get_index_by_session(db, row_model.external_session_id or '')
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
        return cls._index_to_model(row, fallback=conversation)

    @classmethod
    async def _mark_other_group_conversations_not_awarded(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        selected_supplier_id: int | None,
    ) -> None:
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
            if row.status in cls.HARD_TERMINAL_STATUSES:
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
        row = await cls._get_index_by_session(db, conversation_id)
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
    ) -> PurchaseSupplierAiConversationModel:
        if not model.external_session_id:
            return model
        row = await cls._get_index_for_model(db, model)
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
        return cls._index_to_model(row, fallback=model)

    @classmethod
    async def _list_index_models(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None,
        context: dict[str, Any],
    ) -> list[PurchaseSupplierAiConversationModel]:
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
        return [cls._index_to_model(row, context=context) for row in result.scalars().all()]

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
        row = await cls._get_index_by_session(db, conversation_id)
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
    ) -> None:
        row_model = await cls._upsert_conversation_index(db, conversation)
        row = await cls._get_index_by_session(db, row_model.external_session_id or '')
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
    ) -> None:
        row = await cls._get_index_by_session(db, conversation.external_session_id or '')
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
