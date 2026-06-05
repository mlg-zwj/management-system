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
    ProcurementAiQuoteDraftConfirmModel,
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
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.pwd_util import PwdUtil


class PurchaseSupplierAiConversationService:
    VALID_STAGES = {'decision', 'order', 'direct_order'}
    HARD_TERMINAL_STATUSES = {'buyer_rejected', 'not_awarded', 'order_rejected', 'order_finished', 'order_cancelled'}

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
        if stage == 'direct_order':
            external_order = await ProcurementAiAdapter.resolve_direct_order_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
                delivery_due_at=context.get('delivery_due_at'),
                items=context['items'],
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
        await cls._sync_local_order_confirm_from_conversation(
            db,
            updated,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        return updated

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
