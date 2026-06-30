from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import PermissionException, ServiceException
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service import procurement_agent_action_payloads


class ProcurementAgentActionSupportService:
    """采购 Agent action 共享的权限、来源、供应商和消息工具。"""

    ROLE_BUYER = {
        'admin',
        'purchase_manager',
        'purchase_user',
    }
    ROLE_SUPPLIER = {
        'supplier',
    }
    ROLE_FOLLOWUP = ROLE_BUYER | ROLE_SUPPLIER | {
        'warehouse_user',
        'quality_user',
    }
    SUPPLIER_REPLY_TYPES = {'quote_submit', 'accept_order', 'reject_order', 'ship_order'}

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
        payload_for_storage = cls._json_payload(payload)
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
            existing.payload = payload_for_storage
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
            payload=payload_for_storage,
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
        if isinstance(value, dict):
            partner_id = cls._as_int(cls._value(value, 'supplierId', 'supplier_id', 'partnerId', 'partner_id', 'id'))
            partner_code = cls._text(cls._value(value, 'supplierCode', 'supplier_code', 'partnerCode', 'partner_code'))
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
        reply_type = cls._supplier_reply_type(payload)
        dispatch_id = cls._as_int(cls._value(payload, 'dispatchId', 'dispatch_id', 'orderSupplierId', 'order_supplier_id'))
        order_id, order_no = cls._order_reference_from_supplier_payload(payload)
        if order_id is None and order_no:
            order = await PurchaseOrderDao.get_purchase_order_entity_by_order_no(db, order_no)
            if order is not None and int(getattr(order, 'partner_id', 0) or 0) == int(partner_id):
                order_id = int(order.id)
        source_type = cls._clean_text(cls._value(payload, 'sourceType', 'source_type'))
        group_id = cls._as_int(
            cls._value(payload, 'groupId', 'group_id', 'splitGroupId', 'split_group_id', 'decisionGroupId', 'decision_group_id')
        )
        if group_id is None and source_type == 'split_group' and order_id is not None:
            group_id = int(order_id)
        group_no = cls._text(
            cls._value(
                payload,
                'groupNo',
                'group_no',
                'decisionGroupNo',
                'decision_group_no',
                'sourceNo',
                'source_no',
                'externalOrderNo',
                'external_order_no',
            )
        )
        query = select(PurchaseSupplierAiDispatch).where(func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1)
        if dispatch_id:
            query = query.where(PurchaseSupplierAiDispatch.id == int(dispatch_id))
            dispatch = (await db.execute(query.order_by(PurchaseSupplierAiDispatch.id.desc()).limit(1))).scalars().first()
            if dispatch is not None:
                if int(dispatch.supplier_id or 0) != int(partner_id):
                    if order_id is not None:
                        recovered = await cls._recover_purchase_order_dispatch_for_supplier(
                            db,
                            payload=payload,
                            partner_id=partner_id,
                            order_id=int(order_id),
                        )
                        if recovered is not None:
                            return recovered
                    raise PermissionException(message='当前供应商账号无权处理该派发任务')
                return dispatch

        if reply_type == 'quote_submit' and (source_type == 'split_group' or group_id is not None or group_no):
            dispatch = await cls._resolve_split_group_quote_dispatch_for_supplier(
                db,
                payload=payload,
                partner_id=partner_id,
                group_id=group_id,
                group_no=group_no,
            )
            if dispatch is not None:
                return dispatch

        query = select(PurchaseSupplierAiDispatch).where(func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1)
        if order_id:
            query = query.where(
                PurchaseSupplierAiDispatch.source_type == 'purchase_order',
                PurchaseSupplierAiDispatch.source_id == int(order_id),
                PurchaseSupplierAiDispatch.supplier_id == int(partner_id),
            )
        else:
            raise ServiceException(message='供应商回复缺少 dispatchId/orderSupplierId/orderId')
        dispatch = (await db.execute(query.order_by(PurchaseSupplierAiDispatch.id.desc()).limit(1))).scalars().first()
        if dispatch is None:
            dispatch = await cls._recover_purchase_order_dispatch_for_supplier(
                db,
                payload=payload,
                partner_id=partner_id,
                order_id=int(order_id),
            )
        if dispatch is None:
            raise ServiceException(message='供应商 AI 派发任务不存在')
        if int(dispatch.supplier_id or 0) != int(partner_id):
            raise PermissionException(message='当前供应商账号无权处理该派发任务')
        return dispatch

    @classmethod
    def _order_reference_from_supplier_payload(cls, payload: dict[str, Any]) -> tuple[int | None, str | None]:
        order_id: int | None = None
        order_no: str | None = None
        for source in cls._nested_dicts(payload):
            if order_id is None:
                raw_id = cls._value(
                    source,
                    'orderId',
                    'order_id',
                    'purchaseOrderId',
                    'purchase_order_id',
                    'erpOrderId',
                    'erp_order_id',
                    'purchaseOrderErpId',
                    'purchase_order_erp_id',
                    'externalOrderId',
                    'external_order_id',
                )
                order_id = cls._as_int(raw_id) or cls._prefixed_id(raw_id, {'order', 'purchase_order'})
            if order_id is None:
                order_id = cls._prefixed_id(cls._value(source, 'itemKey', 'item_key'), {'order', 'purchase_order'})
            if order_no is None:
                order_no = cls._text(
                    cls._value(
                        source,
                        'orderNo',
                        'order_no',
                        'purchaseOrderNo',
                        'purchase_order_no',
                        'purchase_order_code',
                        'poNo',
                        'po_no',
                    )
                )
            if order_id is not None and order_no:
                break
        return order_id, order_no

    @classmethod
    def _nested_dicts(cls, payload: dict[str, Any]) -> list[dict[str, Any]]:
        seen: set[int] = set()
        result: list[dict[str, Any]] = []
        stack: list[tuple[dict[str, Any], int]] = [(payload, 0)]
        while stack:
            item, depth = stack.pop(0)
            identity = id(item)
            if identity in seen:
                continue
            seen.add(identity)
            result.append(item)
            if depth >= 4:
                continue
            for key in (
                'payload',
                'erpPayload',
                'agentPayload',
                'erpExecutionItem',
                'order',
                'purchaseOrder',
                'reply',
                'selectedOrder',
            ):
                child = item.get(key)
                if isinstance(child, dict):
                    stack.append((child, depth + 1))
        return result

    @classmethod
    def _prefixed_id(cls, value: Any, prefixes: set[str]) -> int | None:
        text = cls._text(value)
        if not text or ':' not in text:
            return None
        prefix, raw_id = text.split(':', 1)
        if prefix.strip().lower() not in prefixes:
            return None
        return cls._as_int(raw_id.strip())

    @classmethod
    async def _recover_purchase_order_dispatch_for_supplier(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        partner_id: int,
        order_id: int,
    ) -> PurchaseSupplierAiDispatch | None:
        order = await PurchaseOrderDao.get_purchase_order_by_id(db, int(order_id))
        if not order or int(order.get('partner_id') or 0) != int(partner_id):
            return None
        supplier = (
            await db.execute(
                select(Partner).where(
                    Partner.id == int(partner_id),
                    func.coalesce(Partner.is_deleted, 0) != 1,
                ).limit(1)
            )
        ).scalars().first()
        now = datetime.now()
        dispatch_payload = {
            'sourceType': 'purchase_order',
            'orderId': int(order_id),
            'orderNo': order.get('order_no'),
            'requestId': order.get('request_id'),
            'requestNo': order.get('request_no'),
            'supplierId': int(partner_id),
            'supplierCode': getattr(supplier, 'partner_code', None),
            'supplierName': order.get('partner_name') or getattr(supplier, 'partner_name', None),
            'recoveredFrom': 'supplier_reply',
            'agentPayload': payload,
        }
        dispatch = PurchaseSupplierAiDispatch(
            source_type='purchase_order',
            source_id=int(order_id),
            source_no=str(order.get('order_no') or order_id),
            supplier_id=int(partner_id),
            supplier_code=getattr(supplier, 'partner_code', None),
            supplier_name=order.get('partner_name') or getattr(supplier, 'partner_name', None),
            stage='accept',
            status='accept_pending',
            priority_index=9999,
            payload=cls._json_payload(dispatch_payload),
            published_at=now,
            external_order_id=str(int(order_id)),
            created_at=now,
            updated_at=now,
            is_deleted=0,
        )
        db.add(dispatch)
        await db.flush()
        return dispatch

    @classmethod
    async def _resolve_split_group_quote_dispatch_for_supplier(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        partner_id: int,
        group_id: int | None,
        group_no: str | None,
    ) -> PurchaseSupplierAiDispatch | None:
        conditions = [
            PurchaseSupplierAiDispatch.source_type == 'split_group',
            PurchaseSupplierAiDispatch.supplier_id == int(partner_id),
            PurchaseSupplierAiDispatch.stage == 'quote',
            func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
        ]
        if group_id is not None:
            conditions.append(PurchaseSupplierAiDispatch.source_id == int(group_id))
        elif group_no:
            conditions.append(PurchaseSupplierAiDispatch.source_no == group_no)
        else:
            return None
        dispatch = (
            await db.execute(
                select(PurchaseSupplierAiDispatch)
                .where(*conditions)
                .order_by(PurchaseSupplierAiDispatch.id.desc())
                .limit(1)
            )
        ).scalars().first()
        if dispatch is not None:
            return dispatch
        return await cls._recover_split_group_quote_dispatch_for_supplier(
            db,
            payload=payload,
            partner_id=partner_id,
            group_id=group_id,
            group_no=group_no,
        )

    @classmethod
    async def _recover_split_group_quote_dispatch_for_supplier(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        partner_id: int,
        group_id: int | None,
        group_no: str | None,
    ) -> PurchaseSupplierAiDispatch | None:
        group = await cls._resolve_split_group_for_recovery(db, group_id=group_id, group_no=group_no)
        if group is None:
            return None
        supplier = (
            await db.execute(
                select(Partner).where(
                    Partner.id == int(partner_id),
                    func.coalesce(Partner.is_deleted, 0) != 1,
                ).limit(1)
            )
        ).scalars().first()
        now = datetime.now()
        dispatch_payload = {
            'sourceType': 'split_group',
            'groupId': int(group.id),
            'groupNo': getattr(group, 'group_no', None),
            'requestId': getattr(group, 'request_id', None),
            'requestNo': getattr(group, 'request_no', None),
            'supplierId': int(partner_id),
            'supplierCode': getattr(supplier, 'partner_code', None),
            'supplierName': getattr(supplier, 'partner_name', None),
            'recoveredFrom': 'supplier_reply',
            'agentPayload': payload,
        }
        dispatch = PurchaseSupplierAiDispatch(
            source_type='split_group',
            source_id=int(group.id),
            source_no=getattr(group, 'group_no', None) or group_no,
            supplier_id=int(partner_id),
            supplier_code=getattr(supplier, 'partner_code', None),
            supplier_name=getattr(supplier, 'partner_name', None),
            stage='quote',
            status='quote_pending',
            priority_index=9999,
            payload=cls._json_payload(dispatch_payload),
            published_at=now,
            external_order_id=str(int(group.id)),
            created_at=now,
            updated_at=now,
            is_deleted=0,
        )
        db.add(dispatch)
        await db.flush()
        return dispatch

    @classmethod
    async def _resolve_split_group_for_recovery(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        group_no: str | None,
    ) -> PurchaseRequestSplitGroup | None:
        if group_id is not None:
            return await PurchaseRequestSplitGroupDao.get_group_by_id(db, int(group_id))
        if not group_no:
            return None
        return (
            await db.execute(
                select(PurchaseRequestSplitGroup).where(
                    PurchaseRequestSplitGroup.group_no == group_no,
                    PurchaseRequestSplitGroup.is_deleted == 0,
                ).limit(1)
            )
        ).scalars().first()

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
        payload_for_storage = cls._json_payload(payload)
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
            payload=payload_for_storage,
            sender_user_id=cls._user_id(current_user),
            sender_name=cls._user_name(current_user),
            sequence_no=int(max_sequence or 0) + 1,
            occurred_at=now,
            created_at=now,
        )
        db.add(message)
        await db.flush()
        return message

    _json_payload = staticmethod(procurement_agent_action_payloads.json_payload)
    _decision_confirm_payload = staticmethod(procurement_agent_action_payloads.decision_confirm_payload)

    @classmethod
    def _payload_for_callback(
        cls,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        current_user: CurrentUserModel,
        event_type: str,
    ) -> dict[str, Any]:
        return procurement_agent_action_payloads.payload_for_callback(
            payload,
            idempotency_key=idempotency_key,
            operator_user_id=cls._user_id(current_user),
            operator_name=cls._user_name(current_user),
            event_type=event_type,
        )

    _idempotency_key = staticmethod(procurement_agent_action_payloads.idempotency_key)
    _supplier_reply_type = staticmethod(procurement_agent_action_payloads.supplier_reply_type)
    _map_supplier_reply_type = staticmethod(procurement_agent_action_payloads.map_supplier_reply_type)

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

    _value = staticmethod(procurement_agent_action_payloads.value)
    _first_path = staticmethod(procurement_agent_action_payloads.first_path)
    _has_any = staticmethod(procurement_agent_action_payloads.has_any)
    _first_dict = staticmethod(procurement_agent_action_payloads.first_dict)
    _first_list = staticmethod(procurement_agent_action_payloads.first_list)
    _present = staticmethod(procurement_agent_action_payloads.present)
    _text = staticmethod(procurement_agent_action_payloads.text)
    _clean_text = staticmethod(procurement_agent_action_payloads.clean_text)
    _as_int = staticmethod(procurement_agent_action_payloads.as_int)
    _number = staticmethod(procurement_agent_action_payloads.number)
    _parse_datetime = staticmethod(procurement_agent_action_payloads.parse_datetime)
    _summary = staticmethod(procurement_agent_action_payloads.summary)
