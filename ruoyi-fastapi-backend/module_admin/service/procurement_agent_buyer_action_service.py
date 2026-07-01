from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procurement_agent_action_support_service import ProcurementAgentActionSupportService
from module_admin.service.procurement_agent_callback_service import ProcurementAgentCallbackService
from module_admin.service.purchase_decision_inquiry_service import PurchaseDecisionInquiryService
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_supplier_ai_dispatch_lifecycle_service import (
    PurchaseSupplierAiDispatchLifecycleService,
)
from utils.log_util import logger


class ProcurementAgentBuyerActionService(ProcurementAgentActionSupportService):
    """采购人员 action：询价、报价结果提交、授单接单。"""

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
            dispatch_payload = await cls._split_group_quote_payload(
                db,
                payload=payload,
                source=source,
                supplier=supplier,
            )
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
                payload=dispatch_payload,
                priority_index=index,
                current_user=current_user,
                now=now,
            )
            await cls._add_message(
                db,
                dispatch,
                dispatch_payload,
                event_type='dispatch_quote',
                idempotency_key=f'{idempotency_key}|{supplier["supplierId"]}',
                role='procurement',
                current_user=current_user,
                now=now,
            )
            dispatch_ids.append(int(dispatch.id))

        await db.commit()
        if source.get('sourceType') == 'split_group' and source.get('sourceId'):
            try:
                sync_result = await PurchaseDecisionService.sync_group_inquiry_to_agent_services(
                    db,
                    group_id=int(source['sourceId']),
                    operator_id=cls._user_id(current_user),
                )
                logger.info(
                    'Agent dispatch inquiry synced to procurement AI successfully: '
                    f"group_id={source['sourceId']}, notification_count={sync_result.get('notificationCount', 0)}"
                )
            except Exception as exc:
                logger.warning(
                    'Agent dispatch inquiry sync to procurement AI failed: '
                    f"group_id={source.get('sourceId')}, error={exc}"
                )
        return {
            'actionName': 'dispatch_quote',
            'idempotencyKey': idempotency_key,
            'duplicate': False,
            'dispatchIds': dispatch_ids,
            'routePreview': route_preview.model_dump(by_alias=True) if route_preview is not None else None,
            'updated': ['dispatch.quote_pending'],
        }

    @classmethod
    async def _split_group_quote_payload(
        cls,
        db: AsyncSession,
        *,
        payload: dict[str, Any],
        source: dict[str, Any],
        supplier: dict[str, Any],
    ) -> dict[str, Any]:
        if source.get('sourceType') != 'split_group' or not source.get('sourceId'):
            return payload
        group_id = int(source['sourceId'])
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if group is None:
            return payload
        details = PurchaseDecisionService._snapshot_group_details(
            await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        )
        if not details:
            return payload

        group_snapshot = PurchaseDecisionService._snapshot_group(group)
        deadline = cls._parse_datetime(
            cls._first_path(
                payload,
                'quoteDeadline',
                'quote_deadline',
                'deadlineAt',
                'deadline_at',
                'deliveryDate',
                'delivery_date',
                'requiredDeliveryDate',
                'required_delivery_date',
                'expectedDate',
                'expected_date',
            )
        )
        if deadline is None:
            deadline = await PurchaseDecisionService._resolve_group_delivery_date(db, group_snapshot)
        scope_json = PurchaseDecisionInquiryService.build_supplier_inquiry_scope(
            group_snapshot,
            details,
            decision_service=PurchaseDecisionService,
        )
        candidate = SimpleNamespace(
            partner_id=supplier.get('supplierId'),
            partner_name=supplier.get('supplierName'),
        )
        dispatch_payload = PurchaseDecisionInquiryService.build_group_dispatch_payload(
            group_snapshot,
            details,
            candidate=candidate,
            scope_json=scope_json,
            deadline=deadline,
        )
        return {
            **payload,
            **dispatch_payload,
            'requestKey': payload.get('requestKey') or payload.get('request_key') or source.get('sourceNo'),
            'supplierIds': payload.get('supplierIds') or payload.get('supplier_ids'),
            'suppliers': payload.get('suppliers'),
            'pricingMode': payload.get('pricingMode') or payload.get('pricing_mode'),
            'suggestedPrice': payload.get('suggestedPrice') or payload.get('suggested_price'),
            'finalConfirmedPrice': payload.get('finalConfirmedPrice') or payload.get('final_confirmed_price'),
            'pricingRemark': payload.get('pricingRemark') or payload.get('pricing_remark'),
            'autoAwardPriced': payload.get('autoAwardPriced', payload.get('auto_award_priced')),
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
                cls._first_path(
                    payload,
                    'deliveryDate',
                    'delivery_date',
                    'promisedDeliveryDate',
                    'promised_delivery_date',
                    'supplierDeliveryDate',
                    'supplier_delivery_date',
                    'quoteDeliveryDate',
                    'quote_delivery_date',
                    'expectedDeliveryDate',
                    'expected_delivery_date',
                    'expectedDate',
                    'expected_date',
                )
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
        final_price = cls._number(
            decision_payload.get('finalConfirmedPrice') or decision_payload.get('final_confirmed_price')
        )
        delivery_date = cls._parse_datetime(
            cls._first_path(
                payload,
                'deliveryDate',
                'delivery_date',
                'promisedDeliveryDate',
                'promised_delivery_date',
                'supplierDeliveryDate',
                'supplier_delivery_date',
                'quoteDeliveryDate',
                'quote_delivery_date',
                'expectedDeliveryDate',
                'expected_delivery_date',
                'expectedDate',
                'expected_date',
            )
        ) or cls._first_path(
            decision_payload,
            'deliveryDate',
            'delivery_date',
            'promisedDeliveryDate',
            'promised_delivery_date',
            'supplierDeliveryDate',
            'supplier_delivery_date',
            'quoteDeliveryDate',
            'quote_delivery_date',
            'expectedDeliveryDate',
            'expected_delivery_date',
            'expectedDate',
            'expected_date',
        )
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
                    raise ServiceException(
                        message='award 需要 supplierId、deliveryDate 和 finalConfirmedPrice 才能确认 ERP 采购决策'
                    )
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
