from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import PermissionException, ServiceException
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import SupplierOrderConfirmModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_callback_service import ProcurementAgentCallbackService
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class ProcurementAgentActionService:
    """Current-user procurement AI action boundary for CAI_GOU."""

    ROLE_BUYER = {
        'admin',
        'purchaser',
        'buyer',
        'purchase_manager',
        'procurement_manager',
        'purchase_staff',
        'purchase_user',
        'entrust_purchase_manager',
        'entrust_purchase_user',
    }
    ROLE_SUPPLIER = {
        'supplier',
        'supplier_user',
        'supplier_manager',
        'entrust_supplier',
        'entrust_supplier_user',
    }
    ROLE_FOLLOWUP = ROLE_BUYER | ROLE_SUPPLIER | {
        'warehouse',
        'warehouse_user',
        'warehouse_staff',
        'warehouse_manager',
        'entrust_warehouse_user',
        'quality',
        'quality_user',
        'quality_manager',
        'qc',
        'qc_user',
        'inspector',
    }
    SUPPLIER_REPLY_TYPES = {'quote_submit', 'accept_order', 'reject_order'}

    @classmethod
    async def handle_action(
        cls,
        db: AsyncSession,
        *,
        action_name: str,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        payload = dict(payload or {})
        handlers = {
            'dispatch_quote': cls.dispatch_quote,
            'submit_quote_results': cls.submit_quote_results,
            'award_supplier_acceptance': cls.award_supplier_acceptance,
            'supplier_reply': cls.supplier_reply,
            'supplier_exception': cls.supplier_exception,
            'followup_status': cls.followup_status,
        }
        handler = handlers.get(action_name)
        if handler is None:
            raise ServiceException(message=f'未知采购 AI action: {action_name}')
        return await handler(db, payload=payload, current_user=current_user)

    @classmethod
    async def dispatch_quote(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_BUYER, 'dispatch_quote')
        idempotency_key = cls._idempotency_key('dispatch_quote', payload)
        duplicate = await cls._duplicate_result(db, idempotency_key)
        if duplicate is not None:
            return duplicate

        source = await cls._resolve_source(db, payload)
        suppliers = await cls._resolve_supplier_inputs(db, payload)
        if not suppliers:
            raise ServiceException(message='发布询价必须指定供应商范围')

        now = datetime.now()
        dispatch_ids: list[int] = []
        for index, supplier in enumerate(suppliers, start=1):
            dispatch = await cls._upsert_dispatch(
                db,
                source_type=source['sourceType'],
                source_id=source['sourceId'],
                source_no=source['sourceNo'],
                supplier_id=supplier['supplierId'],
                supplier_code=supplier.get('supplierCode'),
                supplier_name=supplier.get('supplierName'),
                stage='quote',
                status='quote_pending',
                payload=payload,
                priority_index=index,
                current_user=current_user,
                now=now,
            )
            await cls._add_message(
                db,
                dispatch,
                payload,
                event_type='dispatch_quote',
                idempotency_key=f'{idempotency_key}|{supplier["supplierId"]}',
                role='procurement',
                current_user=current_user,
                now=now,
            )
            dispatch_ids.append(int(dispatch.id))

        await db.commit()
        return {
            'actionName': 'dispatch_quote',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchIds': dispatch_ids,
            'updated': ['dispatch.quote_pending'],
        }

    @classmethod
    async def submit_quote_results(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_BUYER, 'submit_quote_results')
        idempotency_key = cls._idempotency_key('submit_quote_results', payload)
        action_payload = cls._payload_for_callback(
            payload,
            idempotency_key=idempotency_key,
            current_user=current_user,
            event_type='quote_results_submitted',
        )
        result = await ProcurementAgentCallbackService.handle_callback(
            db,
            payload=action_payload,
            default_event_type='quote_results_submitted',
        )
        await db.commit()
        return {
            'actionName': 'submit_quote_results',
            'idempotencyKey': idempotency_key,
            **result,
        }

    @classmethod
    async def award_supplier_acceptance(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_BUYER, 'award_supplier_acceptance')
        idempotency_key = cls._idempotency_key('award_supplier_acceptance', payload)
        duplicate = await cls._duplicate_result(db, idempotency_key)
        if duplicate is not None:
            return duplicate

        group_id = cls._as_int(cls._value(payload, 'groupId', 'group_id', 'splitGroupId', 'split_group_id'))
        order_id = cls._as_int(cls._value(payload, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
        decision_result: dict[str, Any] | None = None
        order_result: dict[str, Any] | None = None

        if group_id:
            group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
            if group is None:
                raise ServiceException(message=f'采购拆单分组不存在: {group_id}')

            if cls._clean_text(getattr(group, 'group_status', None)) != 'decision_confirmed':
                decision_payload = cls._decision_confirm_payload(payload)
                if decision_payload is None:
                    raise ServiceException(message='award 需要 supplierId、deliveryDate 和 finalConfirmedPrice 才能确认 ERP 采购决策')
                decision = await PurchaseDecisionService.confirm_group_decision_services(
                    db,
                    group_id=group_id,
                    payload=decision_payload,
                    operator_id=cls._user_id(current_user) or 0,
                    operator_name=cls._user_name(current_user),
                )
                decision_result = decision.model_dump(by_alias=True)

            group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
            if group is None:
                raise ServiceException(message=f'采购拆单分组不存在: {group_id}')
            order_id = cls._as_int(getattr(group, 'order_id', None)) or order_id
            if not order_id and payload.get('createOrder', payload.get('create_order', True)) is not False:
                created = await PurchaseDecisionService.create_purchase_order_from_group_services(
                    db,
                    group_id=group_id,
                    operator_id=cls._user_id(current_user) or 0,
                    operator_name=cls._user_name(current_user),
                )
                order_result = created.model_dump(by_alias=True)
                if created.orders:
                    order_id = int(created.orders[0].order_id)
                group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)

        supplier = await cls._resolve_award_supplier(db, payload, group_id=group_id, order_id=order_id)
        source = await cls._resolve_source(db, {**payload, 'orderId': order_id} if order_id else payload)
        if order_id:
            source['sourceType'] = 'purchase_order'
            source['sourceId'] = int(order_id)
            source['sourceNo'] = source['sourceNo'] or await cls._order_no(db, int(order_id))

        now = datetime.now()
        dispatch = await cls._upsert_dispatch(
            db,
            source_type=source['sourceType'],
            source_id=source['sourceId'],
            source_no=source['sourceNo'],
            supplier_id=supplier['supplierId'],
            supplier_code=supplier.get('supplierCode'),
            supplier_name=supplier.get('supplierName'),
            stage='accept',
            status='accept_pending',
            payload=payload,
            priority_index=0,
            current_user=current_user,
            now=now,
        )
        await cls._add_message(
            db,
            dispatch,
            payload,
            event_type='award_supplier_acceptance',
            idempotency_key=idempotency_key,
            role='procurement',
            current_user=current_user,
            now=now,
        )
        await db.commit()
        return {
            'actionName': 'award_supplier_acceptance',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchId': int(dispatch.id),
            'orderId': order_id,
            'decision': decision_result,
            'order': order_result,
            'updated': ['dispatch.accept_pending'],
        }

    @classmethod
    async def supplier_reply(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_SUPPLIER, 'supplier_reply')
        partner_id = cls._require_supplier_partner_id(current_user)
        idempotency_key = cls._idempotency_key('supplier_reply', payload)
        duplicate = await cls._duplicate_result(db, idempotency_key)
        if duplicate is not None:
            return duplicate

        reply_type = cls._supplier_reply_type(payload)
        if reply_type not in cls.SUPPLIER_REPLY_TYPES:
            raise ServiceException(message='供应商回复必须明确 replyType: quote_submit / accept_order / reject_order')

        dispatch = await cls._resolve_dispatch_for_supplier(db, payload, partner_id=partner_id)
        if reply_type == 'quote_submit':
            if not cls._has_any(
                payload,
                'finalConfirmedPrice',
                'totalPrice',
                'quoteAmount',
                'linePrices',
                'reply.finalConfirmedPrice',
                'reply.totalPrice',
                'reply.quoteAmount',
                'reply.linePrices',
            ):
                raise ServiceException(message='供应商报价必须包含总价或明细报价')
            return await cls._record_supplier_quote(
                db,
                payload=payload,
                dispatch=dispatch,
                idempotency_key=idempotency_key,
                current_user=current_user,
            )
        if reply_type == 'accept_order':
            return await cls._record_supplier_order_reply(
                db,
                payload=payload,
                dispatch=dispatch,
                idempotency_key=idempotency_key,
                current_user=current_user,
                accepted=True,
            )
        return await cls._record_supplier_order_reply(
            db,
            payload=payload,
            dispatch=dispatch,
            idempotency_key=idempotency_key,
            current_user=current_user,
            accepted=False,
        )

    @classmethod
    async def supplier_exception(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_SUPPLIER, 'supplier_exception')
        partner_id = cls._require_supplier_partner_id(current_user)
        await cls._assert_supplier_payload_scope(db, payload, partner_id=partner_id)
        idempotency_key = cls._idempotency_key('supplier_exception', payload)
        action_payload = cls._payload_for_callback(
            {**payload, 'partnerId': partner_id},
            idempotency_key=idempotency_key,
            current_user=current_user,
            event_type=cls._clean_text(cls._value(payload, 'eventType', 'event_type')) or 'procurement_ai_exception',
        )
        result = await ProcurementAgentCallbackService.handle_callback(
            db,
            payload=action_payload,
            default_event_type='procurement_ai_exception',
        )
        await db.commit()
        return {
            'actionName': 'supplier_exception',
            'idempotencyKey': idempotency_key,
            **result,
        }

    @classmethod
    async def followup_status(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        cls._require_roles(current_user, cls.ROLE_FOLLOWUP, 'followup_status')
        partner_id = cls._partner_id(current_user)
        if partner_id is not None and cls._role_keys(current_user).isdisjoint(cls.ROLE_BUYER):
            await cls._assert_supplier_payload_scope(db, payload, partner_id=int(partner_id))
        idempotency_key = cls._idempotency_key('followup_status', payload)
        action_payload = cls._payload_for_callback(
            payload,
            idempotency_key=idempotency_key,
            current_user=current_user,
            event_type=cls._clean_text(cls._value(payload, 'eventType', 'event_type')) or 'followup_event',
        )
        result = await ProcurementAgentCallbackService.handle_callback(
            db,
            payload=action_payload,
            default_event_type='followup_event',
        )
        await db.commit()
        return {
            'actionName': 'followup_status',
            'idempotencyKey': idempotency_key,
            **result,
        }

    @classmethod
    async def _record_supplier_quote(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        now = datetime.now()
        dispatch.stage = 'quote'
        dispatch.status = 'quote_replied'
        dispatch.reply = payload
        dispatch.replied_at = now
        dispatch.submitted_to_erp_at = now
        dispatch.updated_by = cls._user_id(current_user)
        dispatch.updated_at = now
        await cls._add_message(
            db,
            dispatch,
            payload,
            event_type='supplier_quote_submitted',
            idempotency_key=idempotency_key,
            role='supplier',
            current_user=current_user,
            now=now,
        )
        await db.commit()
        return {
            'actionName': 'supplier_reply',
            'replyType': 'quote_submit',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchId': int(dispatch.id),
            'updated': ['dispatch.quote_replied'],
        }

    @classmethod
    async def _record_supplier_order_reply(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
        accepted: bool,
    ) -> dict[str, Any]:
        partner_id = cls._require_supplier_partner_id(current_user)
        order_id = await cls._resolve_order_id_for_reply(db, payload, dispatch)
        remark = cls._clean_text(
            cls._first_path(payload, 'remark', 'reason', 'reply.remark', 'reply.reason', 'message')
        )
        confirm_info = SupplierOrderConfirmModel(remark=remark)
        if accepted:
            await PurchaseSupplierDeliveryService.accept_supplier_order_services(
                db,
                order_id,
                partner_id,
                confirm_info,
                cls._user_id(current_user),
                cls._user_name(current_user),
            )
            event_type = 'supplier_order_accepted'
            dispatch_status = 'accepted'
        else:
            await PurchaseSupplierDeliveryService.reject_supplier_order_services(
                db,
                order_id,
                partner_id,
                confirm_info,
                cls._user_id(current_user),
                cls._user_name(current_user),
            )
            event_type = 'supplier_order_rejected'
            dispatch_status = 'rejected'

        now = datetime.now()
        dispatch.stage = 'accept'
        dispatch.status = dispatch_status
        dispatch.reply = payload
        dispatch.replied_at = now
        dispatch.submitted_to_erp_at = now
        dispatch.closed_at = now
        dispatch.updated_by = cls._user_id(current_user)
        dispatch.updated_at = now
        await cls._add_message(
            db,
            dispatch,
            payload,
            event_type=event_type,
            idempotency_key=idempotency_key,
            role='supplier',
            current_user=current_user,
            now=now,
        )
        await db.commit()
        return {
            'actionName': 'supplier_reply',
            'replyType': 'accept_order' if accepted else 'reject_order',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchId': int(dispatch.id),
            'orderId': order_id,
            'updated': [f'order.{"accepted" if accepted else "rejected"}', f'dispatch.{dispatch_status}'],
        }

    @classmethod
    async def _upsert_dispatch(
        cls,
        db: AsyncSession,
        *,
        source_type: str,
        source_id: int,
        source_no: str | None,
        supplier_id: int,
        supplier_code: str | None,
        supplier_name: str | None,
        stage: str,
        status: str,
        payload: dict[str, Any],
        priority_index: int,
        current_user: CurrentUserModel,
        now: datetime,
    ) -> PurchaseSupplierAiDispatch:
        existing = (
            await db.execute(
                select(PurchaseSupplierAiDispatch)
                .where(
                    PurchaseSupplierAiDispatch.source_type == source_type,
                    PurchaseSupplierAiDispatch.source_id == int(source_id),
                    PurchaseSupplierAiDispatch.supplier_id == int(supplier_id),
                    PurchaseSupplierAiDispatch.stage == stage,
                    func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                )
                .order_by(PurchaseSupplierAiDispatch.id.desc())
                .limit(1)
            )
        ).scalars().first()
        if existing is not None:
            existing.status = status
            existing.source_no = source_no or existing.source_no
            existing.supplier_code = supplier_code or existing.supplier_code
            existing.supplier_name = supplier_name or existing.supplier_name
            existing.payload = payload
            existing.priority_index = priority_index
            existing.published_at = existing.published_at or now
            existing.updated_by = cls._user_id(current_user)
            existing.updated_at = now
            return existing

        dispatch = PurchaseSupplierAiDispatch(
            source_type=source_type,
            source_id=int(source_id),
            source_no=source_no,
            supplier_id=int(supplier_id),
            supplier_code=supplier_code,
            supplier_name=supplier_name,
            stage=stage,
            status=status,
            priority_index=priority_index,
            payload=payload,
            published_at=now,
            external_order_id=cls._text(cls._value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')),
            external_session_id=cls._text(cls._value(payload, 'externalSessionId', 'external_session_id', 'sessionId')),
            created_by=cls._user_id(current_user),
            updated_by=cls._user_id(current_user),
            created_at=now,
            updated_at=now,
            is_deleted=0,
        )
        db.add(dispatch)
        await db.flush()
        return dispatch

    @classmethod
    async def _resolve_source(cls, db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
        source_type = cls._clean_text(cls._value(payload, 'sourceType', 'source_type'))
        group_id = cls._as_int(cls._value(payload, 'groupId', 'group_id', 'splitGroupId', 'split_group_id'))
        order_id = cls._as_int(cls._value(payload, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
        source_id = cls._as_int(cls._value(payload, 'sourceId', 'source_id'))
        source_no = cls._text(
            cls._value(
                payload,
                'sourceNo',
                'source_no',
                'requestKey',
                'request_key',
                'groupNo',
                'group_no',
                'orderNo',
                'order_no',
            )
        )
        if group_id:
            group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
            if group is None:
                raise ServiceException(message=f'采购拆单分组不存在: {group_id}')
            return {
                'sourceType': source_type or 'split_group',
                'sourceId': int(group_id),
                'sourceNo': source_no or getattr(group, 'group_no', None),
            }
        if order_id:
            return {
                'sourceType': source_type or 'purchase_order',
                'sourceId': int(order_id),
                'sourceNo': source_no or await cls._order_no(db, order_id),
            }
        if source_id:
            return {'sourceType': source_type or 'procurement_action', 'sourceId': int(source_id), 'sourceNo': source_no}
        if source_no:
            return {'sourceType': source_type or 'procurement_request', 'sourceId': 0, 'sourceNo': source_no}
        raise ServiceException(message='采购 AI action 缺少 groupId/orderId/sourceId 等 ERP 来源标识')

    @classmethod
    async def _resolve_supplier_inputs(cls, db: AsyncSession, payload: dict[str, Any]) -> list[dict[str, Any]]:
        raw = cls._value(payload, 'suppliers', 'selectedSuppliers', 'selected_suppliers')
        if raw is None:
            raw = cls._value(payload, 'supplierIds', 'supplier_ids')
        if raw is None:
            raw = cls._value(payload, 'supplierId', 'supplier_id', 'supplierCode', 'supplier_code', 'partnerId', 'partner_id')
        values = raw if isinstance(raw, list) else [raw]
        suppliers: list[dict[str, Any]] = []
        seen: set[int] = set()
        for value in values:
            if value in (None, ''):
                continue
            supplier = await cls._resolve_partner(db, value)
            supplier_id = int(supplier['supplierId'])
            if supplier_id in seen:
                continue
            seen.add(supplier_id)
            suppliers.append(supplier)
        return suppliers

    @classmethod
    async def _resolve_partner(cls, db: AsyncSession, value: Any) -> dict[str, Any]:
        partner_id: int | None = None
        partner_code: str | None = None
        partner_name: str | None = None
        if isinstance(value, dict):
            partner_id = cls._as_int(cls._value(value, 'supplierId', 'supplier_id', 'partnerId', 'partner_id', 'id'))
            partner_code = cls._text(cls._value(value, 'supplierCode', 'supplier_code', 'partnerCode', 'partner_code'))
            partner_name = cls._text(cls._value(value, 'supplierName', 'supplier_name', 'partnerName', 'partner_name', 'name'))
        else:
            text_value = cls._text(value)
            if text_value and text_value.isdigit():
                partner_id = int(text_value)
            else:
                partner_code = text_value

        conditions = []
        if partner_id is not None:
            conditions.append(Partner.id == int(partner_id))
        if partner_code:
            conditions.append(Partner.partner_code == partner_code)
        partner = None
        if conditions:
            partner = (
                await db.execute(
                    select(Partner)
                    .where(or_(*conditions), func.coalesce(Partner.is_deleted, 0) != 1)
                    .limit(1)
                )
            ).scalars().first()
        if partner is not None:
            return {
                'supplierId': int(partner.id),
                'supplierCode': partner.partner_code,
                'supplierName': partner.partner_name,
            }
        raise ServiceException(message=f'供应商不存在或无法识别: {partner_code or value}')

    @classmethod
    async def _resolve_award_supplier(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        group_id: int | None,
        order_id: int | None,
    ) -> dict[str, Any]:
        raw_supplier = cls._value(payload, 'supplierId', 'supplier_id', 'partnerId', 'partner_id', 'supplierCode', 'supplier_code')
        if raw_supplier not in (None, ''):
            return await cls._resolve_partner(db, raw_supplier)
        if group_id:
            group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
            if group is not None and getattr(group, 'supplier_id', None) is not None:
                return await cls._resolve_partner(db, {'supplierId': int(group.supplier_id), 'supplierName': group.supplier_name})
        if order_id:
            order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if order and order.get('partner_id') is not None:
                return await cls._resolve_partner(
                    db,
                    {'supplierId': int(order['partner_id']), 'supplierName': order.get('partner_name')},
                )
        raise ServiceException(message='award 必须能解析出选中供应商')

    @classmethod
    async def _resolve_dispatch_for_supplier(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        partner_id: int,
    ) -> PurchaseSupplierAiDispatch:
        dispatch_id = cls._as_int(cls._value(payload, 'dispatchId', 'dispatch_id', 'orderSupplierId', 'order_supplier_id'))
        order_id = cls._as_int(cls._value(payload, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
        query = select(PurchaseSupplierAiDispatch).where(func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1)
        if dispatch_id:
            query = query.where(PurchaseSupplierAiDispatch.id == int(dispatch_id))
        elif order_id:
            query = query.where(
                PurchaseSupplierAiDispatch.source_type == 'purchase_order',
                PurchaseSupplierAiDispatch.source_id == int(order_id),
                PurchaseSupplierAiDispatch.supplier_id == int(partner_id),
            )
        else:
            raise ServiceException(message='供应商回复缺少 dispatchId/orderSupplierId/orderId')
        dispatch = (await db.execute(query.order_by(PurchaseSupplierAiDispatch.id.desc()).limit(1))).scalars().first()
        if dispatch is None:
            raise ServiceException(message='供应商 AI 派发任务不存在')
        if int(dispatch.supplier_id or 0) != int(partner_id):
            raise PermissionException(message='当前供应商账号无权处理该派发任务')
        return dispatch

    @classmethod
    async def _assert_supplier_payload_scope(cls, db: AsyncSession, payload: dict[str, Any], *, partner_id: int) -> None:
        dispatch_id = cls._as_int(cls._value(payload, 'dispatchId', 'dispatch_id', 'orderSupplierId', 'order_supplier_id'))
        if dispatch_id:
            await cls._resolve_dispatch_for_supplier(db, {'dispatchId': dispatch_id}, partner_id=partner_id)
            return
        order_id = cls._as_int(cls._value(payload, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
        if order_id:
            order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if not order or int(order.get('partner_id') or 0) != int(partner_id):
                raise PermissionException(message='当前供应商账号无权处理该采购订单')
            return
        raise PermissionException(message='供应商采购 AI action 必须关联 dispatchId/orderSupplierId/orderId')

    @classmethod
    async def _resolve_order_id_for_reply(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
    ) -> int:
        order_id = cls._as_int(cls._value(payload, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
        if order_id:
            return int(order_id)
        if dispatch.source_type == 'purchase_order' and dispatch.source_id:
            return int(dispatch.source_id)
        if dispatch.source_type == 'split_group' and dispatch.source_id:
            group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, int(dispatch.source_id))
            if group is not None and getattr(group, 'order_id', None) is not None:
                return int(group.order_id)
        raise ServiceException(message='正式接单/拒单必须关联 ERP 采购订单')

    @classmethod
    async def _order_no(cls, db: AsyncSession, order_id: int) -> str | None:
        order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        return str(order.get('order_no')) if order and order.get('order_no') is not None else None

    @classmethod
    async def _duplicate_result(cls, db: AsyncSession, idempotency_key: str) -> dict[str, Any] | None:
        existing = (
            await db.execute(
                select(PurchaseSupplierAiMessage)
                .where(
                    or_(
                        PurchaseSupplierAiMessage.external_message_id == idempotency_key,
                        PurchaseSupplierAiMessage.external_message_id.like(f'{idempotency_key}|%'),
                    )
                )
                .limit(1)
            )
        ).scalars().first()
        if existing is None:
            return None
        return {
            'idempotencyKey': idempotency_key,
            'dispatchId': existing.dispatch_id,
            'messageId': int(existing.id) if existing.id is not None else None,
            'duplicate': True,
            'updated': [],
        }

    @classmethod
    async def _add_message(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
        *,
        event_type: str,
        idempotency_key: str,
        role: str,
        current_user: CurrentUserModel,
        now: datetime,
    ) -> PurchaseSupplierAiMessage:
        max_sequence = (
            await db.execute(
                select(func.max(PurchaseSupplierAiMessage.sequence_no)).where(
                    PurchaseSupplierAiMessage.dispatch_id == int(dispatch.id)
                )
            )
        ).scalar_one_or_none()
        message = PurchaseSupplierAiMessage(
            dispatch_id=int(dispatch.id),
            external_session_id=dispatch.external_session_id,
            external_message_id=idempotency_key,
            event_type=event_type,
            role=role,
            content=cls._summary(payload, event_type),
            payload=payload,
            sender_user_id=cls._user_id(current_user),
            sender_name=cls._user_name(current_user),
            sequence_no=int(max_sequence or 0) + 1,
            occurred_at=now,
            created_at=now,
        )
        db.add(message)
        await db.flush()
        return message

    @classmethod
    def _decision_confirm_payload(cls, payload: dict[str, Any]) -> PurchaseDecisionConfirmModel | None:
        supplier_id = cls._as_int(cls._value(payload, 'supplierId', 'supplier_id', 'partnerId', 'partner_id'))
        delivery_date = cls._parse_datetime(cls._value(payload, 'deliveryDate', 'delivery_date', 'expectedDate', 'expected_date'))
        final_price = cls._number(cls._value(payload, 'finalConfirmedPrice', 'final_confirmed_price', 'totalPrice', 'total_price'))
        if supplier_id is None or delivery_date is None or final_price is None:
            return None
        return PurchaseDecisionConfirmModel(
            supplierId=supplier_id,
            deliveryDate=delivery_date,
            pricingMode=cls._clean_text(cls._value(payload, 'pricingMode', 'pricing_mode')) or 'supplier_quote',
            suggestedPrice=cls._number(cls._value(payload, 'suggestedPrice', 'suggested_price')),
            finalConfirmedPrice=final_price,
            pricingRemark=cls._text(cls._value(payload, 'pricingRemark', 'pricing_remark', 'remark', 'message')),
        )

    @classmethod
    def _payload_for_callback(
        cls,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        current_user: CurrentUserModel,
        event_type: str,
    ) -> dict[str, Any]:
        return {
            **payload,
            'eventId': payload.get('eventId') or payload.get('event_id') or idempotency_key,
            'eventType': event_type,
            'operatorUserId': cls._user_id(current_user),
            'operatorName': cls._user_name(current_user),
        }

    @classmethod
    def _idempotency_key(cls, action_name: str, payload: dict[str, Any]) -> str:
        explicit = cls._text(cls._value(payload, 'idempotencyKey', 'idempotency_key', 'eventId', 'event_id'))
        if explicit:
            return explicit
        parts = [action_name]
        for key in (
            'requestKey',
            'request_key',
            'dispatchId',
            'dispatch_id',
            'orderSupplierId',
            'order_supplier_id',
            'orderId',
            'order_id',
            'groupId',
            'group_id',
            'supplierId',
            'supplier_id',
            'taskId',
            'task_id',
        ):
            value = cls._text(cls._value(payload, key))
            if value:
                parts.append(value)
        if len(parts) > 1:
            return '|'.join(parts)
        fingerprint = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
        ).hexdigest()[:24]
        return f'{action_name}|{fingerprint}'

    @classmethod
    def _supplier_reply_type(cls, payload: dict[str, Any]) -> str | None:
        explicit = cls._first_path(
            payload,
            'replyType',
            'reply_type',
            'actionType',
            'action_type',
            'reply.replyType',
            'reply.reply_type',
            'reply.actionType',
            'reply.action_type',
        )
        mapped = cls._map_supplier_reply_type(explicit)
        if mapped:
            return mapped
        accepted = cls._first_path(payload, 'reply.accepted', 'accepted')
        if accepted is False:
            return 'reject_order'
        if cls._has_any(
            payload,
            'finalConfirmedPrice',
            'totalPrice',
            'quoteAmount',
            'linePrices',
            'reply.finalConfirmedPrice',
            'reply.totalPrice',
            'reply.quoteAmount',
            'reply.linePrices',
        ):
            return 'quote_submit'
        if accepted is True:
            return 'accept_order'
        return None

    @staticmethod
    def _map_supplier_reply_type(value: Any) -> str | None:
        normalized = str(value or '').strip().lower().replace('.', '_').replace('-', '_')
        return {
            'quote': 'quote_submit',
            'quote_submit': 'quote_submit',
            'supplier_quote': 'quote_submit',
            'supplier_quote_submit': 'quote_submit',
            'accept': 'accept_order',
            'accepted': 'accept_order',
            'accept_order': 'accept_order',
            'order_accept': 'accept_order',
            'reject': 'reject_order',
            'rejected': 'reject_order',
            'reject_order': 'reject_order',
            'order_reject': 'reject_order',
        }.get(normalized)

    @classmethod
    def _require_roles(cls, current_user: CurrentUserModel, allowed: set[str], action_name: str) -> None:
        if cls._is_admin(current_user):
            return
        role_keys = cls._role_keys(current_user)
        if role_keys.isdisjoint(allowed):
            raise PermissionException(
                message=f'当前 ERP 用户角色不能执行采购 AI action: {action_name}'
            )

    @classmethod
    def _require_supplier_partner_id(cls, current_user: CurrentUserModel) -> int:
        partner_id = cls._partner_id(current_user)
        if partner_id is None:
            raise PermissionException(message='当前供应商账号未绑定往来单位，不能执行供应商采购 AI action')
        return int(partner_id)

    @classmethod
    def _role_keys(cls, current_user: CurrentUserModel) -> set[str]:
        keys: set[str] = set()
        for role in list(getattr(current_user, 'roles', []) or []):
            if isinstance(role, str) and role.strip():
                keys.add(role.strip())
        user = getattr(current_user, 'user', None)
        for role in list(getattr(user, 'role', []) or []):
            value = getattr(role, 'role_key', None)
            if value:
                keys.add(str(value).strip())
        return {item for item in keys if item}

    @classmethod
    def _is_admin(cls, current_user: CurrentUserModel) -> bool:
        user = getattr(current_user, 'user', None)
        return bool(getattr(user, 'admin', False)) or cls._user_id(current_user) == 1 or 'admin' in cls._role_keys(current_user)

    @staticmethod
    def _partner_id(current_user: CurrentUserModel) -> int | None:
        user = getattr(current_user, 'user', None)
        value = getattr(user, 'partner_id', None)
        return int(value) if value not in (None, '') else None

    @staticmethod
    def _user_id(current_user: CurrentUserModel) -> int | None:
        user = getattr(current_user, 'user', None)
        value = getattr(user, 'user_id', None)
        return int(value) if value not in (None, '') else None

    @staticmethod
    def _user_name(current_user: CurrentUserModel) -> str | None:
        user = getattr(current_user, 'user', None)
        return (
            str(getattr(user, 'nick_name', None) or getattr(user, 'user_name', None) or '').strip()
            or None
        )

    @staticmethod
    def _value(payload: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in payload:
                return payload.get(key)
        return None

    @classmethod
    def _first_path(cls, payload: dict[str, Any], *paths: str) -> Any:
        for path in paths:
            current: Any = payload
            for part in path.split('.'):
                if not isinstance(current, dict) or part not in current:
                    current = None
                    break
                current = current.get(part)
            if cls._present(current):
                return current
        return None

    @classmethod
    def _has_any(cls, payload: dict[str, Any], *paths: str) -> bool:
        return any(cls._first_path(payload, path) is not None for path in paths)

    @staticmethod
    def _present(value: Any) -> bool:
        if value in (None, ''):
            return False
        if isinstance(value, (dict, list)) and not value:
            return False
        return True

    @staticmethod
    def _text(value: Any) -> str | None:
        if value is None:
            return None
        normalized = str(value).strip()
        return normalized or None

    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return cls._text(value) or ''

    @staticmethod
    def _as_int(value: Any) -> int | None:
        try:
            return int(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        try:
            return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError:
            return None

    @staticmethod
    def _summary(payload: dict[str, Any], event_type: str) -> str:
        summary = payload.get('summary') or payload.get('message') or payload.get('remark') or payload.get('reason')
        return str(summary).strip() if summary else f'采购 AI 当前用户动作: {event_type}'
