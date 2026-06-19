from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import PermissionException, ServiceException
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
)
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import PurchaseSupplierAiDispatch
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    SupplierOrderConfirmModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_callback_service import ProcurementAgentCallbackService
from module_admin.service import procurement_agent_supplier_delivery_payloads
from module_admin.service.procurement_agent_action_support_service import ProcurementAgentActionSupportService
from module_admin.service.procurement_agent_buyer_action_service import ProcurementAgentBuyerActionService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class ProcurementAgentActionService(ProcurementAgentActionSupportService):
    """Current-user procurement AI action boundary for Agent."""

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
        return await ProcurementAgentBuyerActionService.dispatch_quote(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _preview_split_group_route(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        source: dict[str, Any],
        suppliers: list[dict[str, Any]],
    ):
        return await ProcurementAgentBuyerActionService._preview_split_group_route(
            db,
            payload=payload,
            source=source,
            suppliers=suppliers,
        )

    @classmethod
    def _build_priced_split_group_award_payload(
        cls,
        *,
        payload: dict[str, Any],
        route_preview,
        idempotency_key: str,
    ) -> dict[str, Any] | None:
        return ProcurementAgentBuyerActionService._build_priced_split_group_award_payload(
            payload=payload,
            route_preview=route_preview,
            idempotency_key=idempotency_key,
        )

    @classmethod
    def _dispatch_quote_auto_award_enabled(cls, payload: dict[str, Any]) -> bool:
        return ProcurementAgentBuyerActionService._dispatch_quote_auto_award_enabled(payload)

    @classmethod
    def _dispatch_quote_force_inquiry(cls, payload: dict[str, Any]) -> bool:
        return ProcurementAgentBuyerActionService._dispatch_quote_force_inquiry(payload)

    @classmethod
    def _default_pricing_mode(cls, biz_type: Any) -> str:
        return ProcurementAgentBuyerActionService._default_pricing_mode(biz_type)

    @classmethod
    async def submit_quote_results(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentBuyerActionService.submit_quote_results(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def award_supplier_acceptance(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        return await ProcurementAgentBuyerActionService.award_supplier_acceptance(
            db,
            payload=payload,
            current_user=current_user,
        )

    @classmethod
    async def _close_loser_dispatches_after_award(
        cls,
        db: AsyncSession,
        *,
        group_id: int | None,
        selected_supplier_id: int,
        source: dict[str, Any],
        current_user: CurrentUserModel,
    ) -> int:
        return await ProcurementAgentBuyerActionService._close_loser_dispatches_after_award(
            db,
            group_id=group_id,
            selected_supplier_id=selected_supplier_id,
            source=source,
            current_user=current_user,
        )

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
            raise ServiceException(message='供应商回复必须明确 replyType: quote_submit / accept_order / reject_order / ship_order')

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
        if reply_type == 'ship_order':
            return await cls._record_supplier_shipment(
                db,
                payload=payload,
                dispatch=dispatch,
                idempotency_key=idempotency_key,
                current_user=current_user,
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
            event_type=cls._clean_text(cls._value(payload, 'eventType', 'event_type')) or 'supplier_followup_exception',
        )
        result = await ProcurementAgentCallbackService.handle_callback(
            db,
            payload=action_payload,
            default_event_type='supplier_followup_exception',
        )
        erp_exception_id = await cls._create_supplier_delivery_exception_from_payload(
            db,
            payload={**payload, 'partnerId': partner_id},
            partner_id=partner_id,
            current_user=current_user,
        )
        await db.commit()
        updated = list(result.get('updated') or [])
        if erp_exception_id is not None:
            updated.append('delivery_exception.created')
        return {
            'actionName': 'supplier_exception',
            'idempotencyKey': idempotency_key,
            **result,
            'erpExceptionId': erp_exception_id,
            'updated': updated,
        }

    @classmethod
    async def _create_supplier_delivery_exception_from_payload(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        partner_id: int,
        current_user: CurrentUserModel,
    ) -> int | None:
        delivery_id = cls._as_int(
            cls._first_path(
                payload,
                'deliveryId',
                'delivery_id',
                'exception.deliveryId',
                'exception.delivery_id',
                'reply.deliveryId',
                'reply.delivery_id',
                'reply.exception.deliveryId',
                'reply.exception.delivery_id',
            )
        )
        delivery_detail_id = cls._as_int(
            cls._first_path(
                payload,
                'deliveryDetailId',
                'delivery_detail_id',
                'detailId',
                'detail_id',
                'exception.deliveryDetailId',
                'exception.delivery_detail_id',
                'reply.deliveryDetailId',
                'reply.delivery_detail_id',
                'reply.exception.deliveryDetailId',
                'reply.exception.delivery_detail_id',
            )
        )
        order_detail_id = cls._as_int(
            cls._first_path(
                payload,
                'purchaseOrderDetailId',
                'purchase_order_detail_id',
                'orderDetailId',
                'order_detail_id',
                'exception.purchaseOrderDetailId',
                'exception.orderDetailId',
                'reply.purchaseOrderDetailId',
                'reply.orderDetailId',
                'reply.exception.purchaseOrderDetailId',
                'reply.exception.orderDetailId',
            )
        )

        delivery_detail = None
        if delivery_detail_id is not None:
            delivery_detail = await PurchaseSupplierDeliveryDetailDao.get_by_id(db, int(delivery_detail_id))
            if delivery_detail is not None and delivery_id is None:
                delivery_id = cls._as_int(getattr(delivery_detail, 'delivery_id', None))

        if delivery_id is None:
            return None

        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, int(delivery_id))
        if delivery is None:
            return None
        if getattr(delivery, 'partner_id', None) is not None and int(delivery.partner_id) != int(partner_id):
            raise PermissionException(message='当前供应商账号无权反馈该发货单异常')

        if delivery_detail is not None and int(getattr(delivery_detail, 'delivery_id', 0) or 0) != int(delivery_id):
            delivery_detail = None
        if delivery_detail is None:
            detail_rows = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, int(delivery_id))
            if order_detail_id is not None:
                delivery_detail = next(
                    (
                        item
                        for item in detail_rows
                        if int(getattr(item, 'purchase_order_detail_id', 0) or 0) == int(order_detail_id)
                    ),
                    None,
                )
            if delivery_detail is None and len(detail_rows) == 1:
                delivery_detail = detail_rows[0]
        if delivery_detail is None:
            return None

        exception_qty = cls._number(
            cls._first_path(
                payload,
                'exceptionQty',
                'exception_qty',
                'affectedQty',
                'affected_qty',
                'quantity',
                'qty',
                'exception.exceptionQty',
                'exception.qty',
                'reply.exceptionQty',
                'reply.qty',
                'reply.exception.exceptionQty',
                'reply.exception.qty',
            )
        )
        exception_type = (
            cls._clean_text(
                cls._first_path(
                    payload,
                    'exceptionType',
                    'exception_type',
                    'reasonType',
                    'reason_type',
                    'type',
                    'eventType',
                    'event_type',
                    'exception.exceptionType',
                    'exception.type',
                    'reply.exceptionType',
                    'reply.type',
                    'reply.exception.exceptionType',
                    'reply.exception.type',
                )
            )
            or 'supplier_followup_exception'
        )
        remark = (
            cls._text(
                cls._first_path(
                    payload,
                    'remark',
                    'reason',
                    'message',
                    'exceptionRemark',
                    'exception_remark',
                    'exception.remark',
                    'exception.reason',
                    'exception.message',
                    'reply.remark',
                    'reply.reason',
                    'reply.message',
                    'reply.exception.remark',
                    'reply.exception.reason',
                    'reply.exception.message',
                )
            )
            or '供应商异常反馈'
        )
        now = datetime.now()
        exception_row = await PurchaseSupplierDeliveryExceptionDao.add(
            db,
            PurchaseSupplierDeliveryExceptionModel(
                delivery_id=int(delivery_id),
                delivery_detail_id=int(delivery_detail.id),
                purchase_order_id=getattr(delivery_detail, 'purchase_order_id', None)
                or getattr(delivery, 'purchase_order_id', None),
                purchase_order_no=getattr(delivery_detail, 'purchase_order_no', None)
                or getattr(delivery, 'purchase_order_no', None),
                purchase_order_detail_id=getattr(delivery_detail, 'purchase_order_detail_id', None),
                partner_id=getattr(delivery, 'partner_id', None),
                partner_name=getattr(delivery, 'partner_name', None),
                material_id=getattr(delivery_detail, 'material_id', None),
                material_no=getattr(delivery_detail, 'material_no', None),
                material_name=getattr(delivery_detail, 'material_name', None),
                exception_qty=exception_qty if exception_qty is not None else 0,
                exception_type=exception_type,
                remark=remark,
                process_status='created',
                created_by=cls._user_id(current_user),
                created_at=now,
            ),
        )
        return int(exception_row.id) if getattr(exception_row, 'id', None) is not None else None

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
        payload = cls._quote_reply_payload_with_erp_delivery(dispatch=dispatch, payload=payload)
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
    def _quote_reply_payload_with_erp_delivery(
        cls,
        *,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        normalized = dict(payload)
        cls._remove_delivery_fields(normalized)
        delivery_date = cls._payload_delivery_text(dispatch.payload)
        if delivery_date:
            normalized['deliveryDate'] = delivery_date
        reply = normalized.get('reply')
        if isinstance(reply, dict):
            normalized_reply = dict(reply)
            cls._remove_delivery_fields(normalized_reply)
            if delivery_date:
                normalized_reply['deliveryDate'] = delivery_date
            normalized['reply'] = normalized_reply
        return normalized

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
        if accepted:
            payload = await cls._order_reply_payload_with_erp_delivery(
                db,
                order_id=order_id,
                dispatch=dispatch,
                payload=payload,
            )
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
    async def _order_reply_payload_with_erp_delivery(
        cls,
        db: AsyncSession,
        *,
        order_id: int,
        dispatch: PurchaseSupplierAiDispatch,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        normalized = dict(payload)
        cls._remove_delivery_fields(normalized)
        delivery_date = await cls._erp_order_delivery_text(db, order_id)
        delivery_date = delivery_date or cls._payload_delivery_text(dispatch.payload)
        if delivery_date:
            normalized['deliveryDate'] = delivery_date
        reply = normalized.get('reply')
        if isinstance(reply, dict):
            normalized_reply = dict(reply)
            cls._remove_delivery_fields(normalized_reply)
            if delivery_date:
                normalized_reply['deliveryDate'] = delivery_date
            normalized['reply'] = normalized_reply
        return normalized

    @classmethod
    async def _erp_order_delivery_text(cls, db: AsyncSession, order_id: int) -> str | None:
        order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not order:
            return None
        return cls._payload_delivery_text(order) or cls._text(order.get('expected_date'))

    @classmethod
    def _payload_delivery_text(cls, payload: Any) -> str | None:
        return procurement_agent_supplier_delivery_payloads.payload_delivery_text(payload)

    @staticmethod
    def _remove_delivery_fields(payload: dict[str, Any]) -> None:
        procurement_agent_supplier_delivery_payloads.remove_delivery_fields(payload)

    @classmethod
    async def _record_supplier_shipment(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        dispatch: PurchaseSupplierAiDispatch,
        idempotency_key: str,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        partner_id = cls._require_supplier_partner_id(current_user)
        order_id = await cls._resolve_order_id_for_reply(db, payload, dispatch)
        delivery_payload = cls._delivery_model_from_supplier_reply(payload, order_id=order_id)
        delivery = await PurchaseSupplierDeliveryService.add_delivery_services(
            db,
            delivery_payload,
            partner_id,
            cls._user_id(current_user),
        )

        now = datetime.now()
        dispatch.stage = 'followup'
        dispatch.status = 'shipped'
        dispatch.reply = {**payload, 'deliveryId': int(delivery.id), 'deliveryNo': delivery.delivery_no}
        dispatch.replied_at = now
        dispatch.submitted_to_erp_at = now
        dispatch.closed_at = None
        dispatch.closed_reason = None
        dispatch.updated_by = cls._user_id(current_user)
        dispatch.updated_at = now
        await cls._add_message(
            db,
            dispatch,
            payload,
            event_type='supplier_order_shipped',
            idempotency_key=idempotency_key,
            role='supplier',
            current_user=current_user,
            now=now,
        )
        await db.commit()
        return {
            'actionName': 'supplier_reply',
            'replyType': 'ship_order',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchId': int(dispatch.id),
            'orderId': order_id,
            'deliveryId': int(delivery.id),
            'deliveryNo': delivery.delivery_no,
            'updated': ['delivery.shipping', 'dispatch.shipped', 'message_center.warehouse_delivery_notice'],
        }

    @classmethod
    def _delivery_model_from_supplier_reply(
        cls,
        payload: dict[str, Any],
        *,
        order_id: int,
    ) -> PurchaseSupplierDeliveryModel:
        return procurement_agent_supplier_delivery_payloads.delivery_model_from_supplier_reply(
            payload,
            order_id=order_id,
            default_receive_mode=PurchaseSupplierDeliveryService.COMPANY_WAREHOUSE,
        )
