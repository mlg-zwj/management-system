from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import PermissionException, ServiceException
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
)
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    SupplierOrderConfirmModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_callback_service import ProcurementAgentCallbackService
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_supplier_ai_dispatch_lifecycle_service import (
    PurchaseSupplierAiDispatchLifecycleService,
)
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class ProcurementAgentActionService:
    """Current-user procurement AI action boundary for Agent."""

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
    SUPPLIER_REPLY_TYPES = {'quote_submit', 'accept_order', 'reject_order', 'ship_order'}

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

        route_preview = await cls._preview_split_group_route(
            db,
            payload=payload,
            source=source,
            suppliers=suppliers,
        )
        if route_preview is not None and route_preview.route_status == 'blocked':
            return {
                'actionName': 'dispatch_quote',
                'idempotencyKey': idempotency_key,
                'duplicate': False,
                'blocked': True,
                'routePreview': route_preview.model_dump(by_alias=True),
                'updated': ['dispatch.blocked_by_erp_route_preview'],
            }
        if (
            route_preview is not None
            and route_preview.route_status == 'manual_review'
            and route_preview.should_dispatch_quote is False
            and not cls._dispatch_quote_force_inquiry(payload)
        ):
            return {
                'actionName': 'dispatch_quote',
                'idempotencyKey': idempotency_key,
                'duplicate': False,
                'manualReview': True,
                'routePreview': route_preview.model_dump(by_alias=True),
                'updated': ['dispatch.manual_review_by_erp_route_preview'],
            }

        auto_award_payload = cls._build_priced_split_group_award_payload(
            payload=payload,
            route_preview=route_preview,
            idempotency_key=idempotency_key,
        )
        if auto_award_payload is not None:
            result = await cls.award_supplier_acceptance(
                db,
                payload=auto_award_payload,
                current_user=current_user,
            )
            return {
                **result,
                'requestedActionName': 'dispatch_quote',
                'autoRouted': True,
                'routeReason': route_preview.route_status if route_preview is not None else 'split_group_priced',
                'routePreview': route_preview.model_dump(by_alias=True) if route_preview is not None else None,
                'updated': [*result.get('updated', []), 'dispatch.auto_routed_to_accept'],
            }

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
            'routePreview': route_preview.model_dump(by_alias=True) if route_preview is not None else None,
            'updated': ['dispatch.quote_pending'],
        }

    @classmethod
    async def _preview_split_group_route(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        source: dict[str, Any],
        suppliers: list[dict[str, Any]],
    ):
        if source.get('sourceType') != 'split_group' or not source.get('sourceId'):
            return None
        supplier_ids = [
            int(supplier['supplierId'])
            for supplier in suppliers
            if cls._as_int(supplier.get('supplierId')) is not None
        ]
        return await PurchaseDecisionService.preview_group_route_services(
            db,
            group_id=int(source['sourceId']),
            supplier_ids=supplier_ids,
            delivery_date=cls._parse_datetime(
                cls._value(payload, 'deliveryDate', 'delivery_date', 'expectedDate', 'expected_date')
            ),
            pricing_mode=cls._clean_text(cls._value(payload, 'pricingMode', 'pricing_mode')),
        )

    @classmethod
    def _build_priced_split_group_award_payload(
        cls,
        *,
        payload: dict[str, Any],
        route_preview,
        idempotency_key: str,
    ) -> dict[str, Any] | None:
        if not cls._dispatch_quote_auto_award_enabled(payload):
            return None
        if route_preview is None or getattr(route_preview, 'route_status', None) != 'direct_award':
            return None
        decision_payload = (
            route_preview.decision_payload
            if isinstance(getattr(route_preview, 'decision_payload', None), dict)
            else {}
        )
        supplier_id = cls._as_int(decision_payload.get('supplierId') or decision_payload.get('supplier_id'))
        final_price = cls._number(decision_payload.get('finalConfirmedPrice') or decision_payload.get('final_confirmed_price'))
        delivery_date = cls._parse_datetime(
            cls._value(payload, 'deliveryDate', 'delivery_date', 'expectedDate', 'expected_date')
        ) or decision_payload.get('deliveryDate') or decision_payload.get('delivery_date')
        pricing_mode = cls._clean_text(
            cls._value(payload, 'pricingMode', 'pricing_mode')
            or decision_payload.get('pricingMode')
            or decision_payload.get('pricing_mode')
        )
        if supplier_id is None or final_price is None or delivery_date is None or not pricing_mode:
            return None
        remark = (
            cls._text(cls._value(payload, 'pricingRemark', 'pricing_remark', 'remark', 'message'))
            or cls._text(decision_payload.get('pricingRemark') or decision_payload.get('pricing_remark'))
            or 'Agent 按 ERP 路由预览识别到拆单组已有完整价格，自动转入供应商接单确认'
        )
        return {
            **payload,
            'idempotencyKey': idempotency_key,
            'groupId': int(route_preview.group_id),
            'supplierId': supplier_id,
            'supplierName': decision_payload.get('supplierName') or decision_payload.get('supplier_name'),
            'deliveryDate': delivery_date,
            'pricingMode': pricing_mode,
            'suggestedPrice': cls._number(cls._value(payload, 'suggestedPrice', 'suggested_price')) or final_price,
            'finalConfirmedPrice': final_price,
            'pricingRemark': remark,
            'createOrder': payload.get('createOrder', payload.get('create_order', True)),
        }

    @classmethod
    def _dispatch_quote_auto_award_enabled(cls, payload: dict[str, Any]) -> bool:
        if cls._dispatch_quote_force_inquiry(payload):
            return False
        explicit = cls._first_path(payload, 'autoAwardPriced', 'auto_award_priced')
        return explicit is not False

    @classmethod
    def _dispatch_quote_force_inquiry(cls, payload: dict[str, Any]) -> bool:
        return cls._first_path(payload, 'forceInquiry', 'force_inquiry', 'quoteOnly', 'quote_only') is True

    @classmethod
    def _default_pricing_mode(cls, biz_type: Any) -> str:
        normalized = cls._clean_text(biz_type).lower()
        if normalized in {'steel', 'steel_plate'}:
            return 'weight_based'
        if normalized in {'hardware', 'hardware_standard'}:
            return 'detail_sum'
        return 'system_price'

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

            group_status = cls._clean_text(getattr(group, 'group_status', None))
            if group_status == 'ordered':
                order_id = cls._as_int(getattr(group, 'order_id', None)) or order_id
            elif group_status != 'decision_confirmed':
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
                try:
                    created = await PurchaseDecisionService.create_purchase_order_from_group_services(
                        db,
                        group_id=group_id,
                        operator_id=cls._user_id(current_user) or 0,
                        operator_name=cls._user_name(current_user),
                    )
                    order_result = created.model_dump(by_alias=True)
                    if created.orders:
                        order_id = int(created.orders[0].order_id)
                except ValueError as exc:
                    if '已生成采购订单' not in str(exc):
                        raise
                    group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
                    order_id = cls._as_int(getattr(group, 'order_id', None)) if group is not None else None
                    if not order_id:
                        raise
                    order_result = {'duplicateOrder': True, 'existingOrderId': order_id}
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
        closed_loser_count = await cls._close_loser_dispatches_after_award(
            db,
            group_id=group_id,
            selected_supplier_id=supplier['supplierId'],
            source=source,
            current_user=current_user,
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
            'closedLoserDispatchCount': closed_loser_count,
            'updated': [
                'dispatch.accept_pending',
                *(['dispatch.loser_closed'] if closed_loser_count > 0 else []),
            ],
        }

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
        total = 0
        if group_id:
            total += await PurchaseSupplierAiDispatchLifecycleService.close_non_selected_dispatches_for_source(
                db,
                source_type='split_group',
                source_id=int(group_id),
                selected_supplier_id=int(selected_supplier_id),
                source_no=source.get('sourceNo'),
                closed_reason='未中标/比价结束',
                operator_id=cls._user_id(current_user),
            )
        if source.get('sourceType') == 'purchase_order' and source.get('sourceId'):
            total += await PurchaseSupplierAiDispatchLifecycleService.close_non_selected_dispatches_for_source(
                db,
                source_type='purchase_order',
                source_id=int(source['sourceId']),
                selected_supplier_id=int(selected_supplier_id),
                source_no=source.get('sourceNo'),
                closed_reason='未中标/比价结束',
                operator_id=cls._user_id(current_user),
            )
        return total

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
        if not isinstance(payload, dict):
            return None
        for key in (
            'deliveryDate',
            'delivery_date',
            'deliveryDueAt',
            'delivery_due_at',
            'expectedDate',
            'expected_date',
            'requiredDeliveryDate',
            'required_delivery_date',
            'deliveryDeadline',
            'delivery_deadline',
        ):
            value = cls._text(payload.get(key))
            if value:
                return value
        for key in ('awardPayload', 'erpPayload', 'payload', 'order'):
            value = cls._payload_delivery_text(payload.get(key))
            if value:
                return value
        return None

    @staticmethod
    def _remove_delivery_fields(payload: dict[str, Any]) -> None:
        for key in (
            'deliveryDate',
            'delivery_date',
            'deliveryDays',
            'delivery_days',
            'expectedDate',
            'expected_date',
        ):
            payload.pop(key, None)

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
        delivery_source = cls._first_dict(
            payload,
            'delivery',
            'shipment',
            'ship',
            'reply.delivery',
            'reply.shipment',
            'reply.ship',
        ) or payload
        detail_values = cls._first_list(
            delivery_source,
            'detailList',
            'detail_list',
            'details',
            'lines',
            'items',
        ) or cls._first_list(
            payload,
            'detailList',
            'detail_list',
            'deliveryDetails',
            'delivery_details',
            'shipment.detailList',
            'shipment.details',
            'reply.detailList',
            'reply.deliveryDetails',
            'reply.delivery.detailList',
            'reply.delivery.details',
        )
        if not detail_values:
            raise ServiceException(message='供应商发货必须包含发货明细 detailList')

        receive_mode = (
            cls._clean_text(
                cls._first_path(
                    delivery_source,
                    'receiveMode',
                    'receive_mode',
                    'destination.receiveMode',
                    'destination.receive_mode',
                )
            )
            or PurchaseSupplierDeliveryService.COMPANY_WAREHOUSE
        )
        receive_site_id = cls._as_int(
            cls._first_path(
                delivery_source,
                'receiveSiteId',
                'receive_site_id',
                'destination.receiveSiteId',
                'destination.receive_site_id',
            )
        )
        detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
        for item in detail_values:
            if not isinstance(item, dict):
                raise ServiceException(message='供应商发货明细格式不正确')
            detail_order_id = cls._as_int(cls._value(item, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id'))
            order_detail_id = cls._as_int(
                cls._value(
                    item,
                    'purchaseOrderDetailId',
                    'purchase_order_detail_id',
                    'orderDetailId',
                    'order_detail_id',
                    'detailId',
                    'detail_id',
                    'id',
                )
            )
            delivery_qty = cls._number(
                cls._value(item, 'deliveryQty', 'delivery_qty', 'shipQty', 'ship_qty', 'quantity', 'qty')
            )
            if order_detail_id is None:
                raise ServiceException(message='供应商发货明细缺少采购订单明细ID')
            if delivery_qty is None or delivery_qty <= 0:
                raise ServiceException(message='供应商发货明细数量必须大于0')
            detail_list.append(
                PurchaseSupplierDeliveryDetailModel(
                    purchase_order_id=detail_order_id or order_id,
                    purchase_order_detail_id=order_detail_id,
                    receive_mode=cls._clean_text(cls._value(item, 'receiveMode', 'receive_mode')) or receive_mode,
                    receive_site_id=cls._as_int(cls._value(item, 'receiveSiteId', 'receive_site_id')) or receive_site_id,
                    source_direct_delivery_id=cls._as_int(
                        cls._value(item, 'sourceDirectDeliveryId', 'source_direct_delivery_id', 'directDeliveryId', 'direct_delivery_id')
                    ),
                    delivery_qty=delivery_qty,
                    remark=cls._text(cls._value(item, 'remark', 'message')),
                )
            )

        return PurchaseSupplierDeliveryModel(
            delivery_no=cls._text(cls._value(delivery_source, 'deliveryNo', 'delivery_no', 'shipmentNo', 'shipment_no')),
            purchase_order_id=order_id,
            logistics_no=cls._text(cls._value(delivery_source, 'logisticsNo', 'logistics_no', 'trackingNo', 'tracking_no')),
            delivery_time=cls._parse_datetime(cls._value(delivery_source, 'deliveryTime', 'delivery_time', 'shippedAt', 'shipped_at')),
            expected_arrival_time=cls._parse_datetime(
                cls._value(delivery_source, 'expectedArrivalTime', 'expected_arrival_time', 'arrivalEta', 'arrival_eta')
            ),
            receive_mode=receive_mode,
            receive_site_id=receive_site_id,
            receive_site_name=cls._text(
                cls._first_path(delivery_source, 'receiveSiteName', 'receive_site_name', 'destination.receiveSiteName')
            ),
            receive_site_type=cls._text(
                cls._first_path(delivery_source, 'receiveSiteType', 'receive_site_type', 'destination.receiveSiteType')
            ),
            receiver_partner_id=cls._as_int(
                cls._first_path(delivery_source, 'receiverPartnerId', 'receiver_partner_id', 'destination.receiverPartnerId')
            ),
            receiver_partner_name=cls._text(
                cls._first_path(
                    delivery_source,
                    'receiverPartnerName',
                    'receiver_partner_name',
                    'destination.receiverPartnerName',
                )
            ),
            receiver_address=cls._text(
                cls._first_path(delivery_source, 'receiverAddress', 'receiver_address', 'destination.receiverAddress')
            ),
            remark=cls._text(cls._value(delivery_source, 'remark', 'message', 'note')),
            detail_list=detail_list,
        )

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

    @staticmethod
    def _json_payload(payload: dict[str, Any]) -> dict[str, Any]:
        encoded = jsonable_encoder(payload)
        return encoded if isinstance(encoded, dict) else {}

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
            'deliveryNo',
            'delivery_no',
            'shipmentNo',
            'shipment_no',
            'logisticsNo',
            'logistics_no',
            'trackingNo',
            'tracking_no',
        ):
            value = cls._text(cls._value(payload, key))
            if value:
                parts.append(value)
        for path in (
            'delivery.deliveryNo',
            'delivery.delivery_no',
            'delivery.logisticsNo',
            'delivery.logistics_no',
            'shipment.deliveryNo',
            'shipment.logisticsNo',
            'reply.delivery.deliveryNo',
            'reply.delivery.logisticsNo',
            'reply.shipment.deliveryNo',
            'reply.shipment.logisticsNo',
        ):
            value = cls._text(cls._first_path(payload, path))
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
        if cls._first_path(payload, 'shipped', 'isShipped', 'reply.shipped', 'reply.isShipped') is True:
            return 'ship_order'
        if cls._has_any(
            payload,
            'deliveryNo',
            'delivery_no',
            'logisticsNo',
            'logistics_no',
            'deliveryDetails',
            'delivery_details',
            'detailList',
            'detail_list',
            'shipment.detailList',
            'shipment.details',
            'reply.delivery.detailList',
            'reply.delivery.details',
        ):
            return 'ship_order'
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
            'ship': 'ship_order',
            'shipped': 'ship_order',
            'shipping': 'ship_order',
            'shipment': 'ship_order',
            'delivery': 'ship_order',
            'delivery_submit': 'ship_order',
            'supplier_delivery': 'ship_order',
            'ship_order': 'ship_order',
            'order_ship': 'ship_order',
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

    @classmethod
    def _first_dict(cls, payload: dict[str, Any], *paths: str) -> dict[str, Any] | None:
        for path in paths:
            value = cls._first_path(payload, path)
            if isinstance(value, dict):
                return value
        return None

    @classmethod
    def _first_list(cls, payload: dict[str, Any], *paths: str) -> list[Any] | None:
        for path in paths:
            value = cls._first_path(payload, path)
            if isinstance(value, list):
                return value
        return None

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
