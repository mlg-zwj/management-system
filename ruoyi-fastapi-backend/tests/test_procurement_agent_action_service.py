import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
config_database_stub.async_engine = None
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.service.procurement_agent_action_service import ProcurementAgentActionService
from module_admin.service.procurement_agent_buyer_action_service import ProcurementAgentBuyerActionService
from module_admin.service.procurement_agent_supplier_action_service import ProcurementAgentSupplierActionService
from module_admin.service import procurement_agent_supplier_delivery_payloads
from module_admin.service.purchase_supplier_quote_service import PurchaseSupplierQuoteService
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionRoutePreviewModel


class _ScalarResult:
    def __init__(self, value):
        self.value = value

    def scalars(self):
        return self

    def first(self):
        return self.value


class ProcurementAgentActionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_json_payload_serializes_datetime_for_jsonb_storage(self):
        payload = ProcurementAgentActionService._json_payload(
            {
                'groupId': 41,
                'deliveryDate': datetime(2026, 6, 30, 8, 15, 0),
            }
        )

        self.assertEqual(payload['deliveryDate'], '2026-06-30T08:15:00')

    def test_supplier_quote_line_total_multiplies_quantity(self):
        total = PurchaseSupplierQuoteService._line_prices_total(
            [
                {'quotedPrice': 8, 'quantity': 2},
                {'unitPrice': '9.5', 'orderQuantity': '3'},
            ]
        )

        self.assertEqual(total, 44.5)

    async def test_supplier_quote_normalization_uses_authoritative_group_quantities(self):
        dispatch = SimpleNamespace(source_type='split_group', source_id=41, payload={})
        detail_rows = [
            SimpleNamespace(
                request_detail_id=11,
                material_no='M1',
                material_name='钣金件',
                specification='A01',
                group_quantity=2,
            ),
            SimpleNamespace(
                request_detail_id=12,
                material_no='M2',
                material_name='定位块',
                specification='B02',
                group_quantity=6,
            ),
        ]

        with patch(
            'module_admin.service.purchase_supplier_quote_service.PurchaseRequestSplitGroupDao.list_group_details',
            AsyncMock(return_value=detail_rows),
        ):
            reply = await PurchaseSupplierQuoteService.normalize_split_group_quote_reply(
                SimpleNamespace(execute=AsyncMock()),
                dispatch,
                {
                    'linePrices': [
                        {'detailIndex': 1, 'quotedPrice': 8, 'quantity': 1},
                        {'detailIndex': 2, 'quotedPrice': 8, 'quantity': 1},
                    ],
                    'totalPrice': 16,
                },
            )

        self.assertEqual(reply['totalPrice'], 64)
        self.assertEqual(reply['finalConfirmedPrice'], 64)
        self.assertEqual(reply['linePrices'][0]['requestDetailId'], 11)
        self.assertEqual(reply['linePrices'][0]['quantity'], 2)
        self.assertEqual(reply['linePrices'][1]['requestDetailId'], 12)
        self.assertEqual(reply['linePrices'][1]['quantity'], 6)

    async def test_supplier_quote_top_level_unit_price_expands_to_group_details(self):
        dispatch = SimpleNamespace(source_type='split_group', source_id=42, payload={})
        detail_rows = [
            SimpleNamespace(request_detail_id=21, material_name='顶料销', specification='A01', group_quantity=2),
            SimpleNamespace(request_detail_id=22, material_name='定位片', specification='B01', group_quantity=1),
        ]

        with patch(
            'module_admin.service.purchase_supplier_quote_service.PurchaseRequestSplitGroupDao.list_group_details',
            AsyncMock(return_value=detail_rows),
        ):
            reply = await PurchaseSupplierQuoteService.normalize_split_group_quote_reply(
                SimpleNamespace(execute=AsyncMock()),
                dispatch,
                {'unitPrice': 8, 'linePrices': [], 'totalPrice': None},
            )

        self.assertEqual(reply['totalPrice'], 24)
        self.assertEqual([item['quantity'] for item in reply['linePrices']], [2, 1])
        self.assertEqual([item['quotedPrice'] for item in reply['linePrices']], [8, 8])

    async def test_action_facade_delegates_buyer_actions(self):
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        with patch.object(
            ProcurementAgentBuyerActionService,
            'dispatch_quote',
            AsyncMock(return_value={'actionName': 'dispatch_quote'}),
        ) as dispatch_quote:
            result = await ProcurementAgentActionService.dispatch_quote(
                SimpleNamespace(),
                payload={'groupId': 41},
                current_user=current_user,
            )

        self.assertEqual(result['actionName'], 'dispatch_quote')
        dispatch_quote.assert_awaited_once()

    async def test_action_facade_delegates_supplier_actions(self):
        current_user = SimpleNamespace(
            roles=['supplier'],
            user=SimpleNamespace(
                user_id=9,
                nick_name='供应商用户',
                user_name='supplier',
                admin=False,
                partner_id=88,
                role=[],
            ),
        )
        with patch.object(
            ProcurementAgentSupplierActionService,
            'supplier_reply',
            AsyncMock(return_value={'actionName': 'supplier_reply'}),
        ) as supplier_reply:
            result = await ProcurementAgentActionService.supplier_reply(
                SimpleNamespace(),
                payload={'dispatchId': 601},
                current_user=current_user,
            )

        self.assertEqual(result['actionName'], 'supplier_reply')
        supplier_reply.assert_awaited_once()

    async def test_dispatch_quote_auto_routes_priced_split_group_to_acceptance(self):
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        route_preview = PurchaseDecisionRoutePreviewModel(
            group_id=41,
            group_no='SG-41',
            route_status='direct_award',
            price_status='priced',
            route_reason='候选供应商已有完整价格，可直接确认采购决策并生成采购订单',
            delivery_date=datetime(2026, 6, 30),
            pricing_mode='weight_based',
            recommended_supplier_id=920216,
            recommended_supplier_name='钢料供应商A',
            suggested_price=149.03,
            final_confirmed_price=149.03,
            can_confirm_decision=True,
            can_create_order=True,
            supplier_count=2,
            priced_supplier_count=1,
            unpriced_supplier_count=1,
            decision_payload={
                'groupId': 41,
                'supplierId': 920216,
                'supplierName': '钢料供应商A',
                'deliveryDate': datetime(2026, 6, 30),
                'pricingMode': 'weight_based',
                'suggestedPrice': 149.03,
                'finalConfirmedPrice': 149.03,
            },
        )

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'split_group', 'sourceId': 41, 'sourceNo': 'SG-41'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_supplier_inputs',
                AsyncMock(
                    return_value=[
                        {'supplierId': 920216, 'supplierName': '钢料供应商A'},
                        {'supplierId': 920208, 'supplierName': '钢料供应商B'},
                    ]
                ),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.preview_group_route_services',
                AsyncMock(return_value=route_preview),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                'award_supplier_acceptance',
                AsyncMock(
                    return_value={
                        'actionName': 'award_supplier_acceptance',
                        'dispatchId': 501,
                        'updated': ['dispatch.accept_pending'],
                    }
                ),
            ) as award,
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock()) as upsert_dispatch,
        ):
            result = await ProcurementAgentBuyerActionService.dispatch_quote(
                SimpleNamespace(),
                payload={'groupId': 41, 'supplierIds': [920216, 920208]},
                current_user=current_user,
            )

        self.assertTrue(result['autoRouted'])
        self.assertEqual(result['routeReason'], 'direct_award')
        self.assertEqual(result['routePreview']['routeStatus'], 'direct_award')
        self.assertIn('dispatch.auto_routed_to_accept', result['updated'])
        award_payload = award.await_args.kwargs['payload']
        self.assertEqual(award_payload['supplierId'], 920216)
        self.assertEqual(award_payload['finalConfirmedPrice'], 149.03)
        self.assertEqual(award_payload['suggestedPrice'], 149.03)
        self.assertEqual(award_payload['pricingMode'], 'weight_based')
        upsert_dispatch.assert_not_awaited()

    async def test_dispatch_quote_blocks_when_erp_route_preview_blocks_group(self):
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        route_preview = PurchaseDecisionRoutePreviewModel(
            group_id=41,
            group_no='SG-41',
            route_status='blocked',
            price_status='blocked',
            route_reason='当前拆单组已生成采购订单，不能重复询价或下单',
            blocked_reason='ordered',
        )

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'split_group', 'sourceId': 41, 'sourceNo': 'SG-41'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_supplier_inputs',
                AsyncMock(return_value=[{'supplierId': 920216, 'supplierName': '钢料供应商A'}]),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.preview_group_route_services',
                AsyncMock(return_value=route_preview),
            ),
            patch.object(ProcurementAgentBuyerActionService, 'award_supplier_acceptance', AsyncMock()) as award,
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock()) as upsert_dispatch,
        ):
            result = await ProcurementAgentBuyerActionService.dispatch_quote(
                SimpleNamespace(),
                payload={'groupId': 41, 'supplierIds': [920216]},
                current_user=current_user,
            )

        self.assertTrue(result['blocked'])
        self.assertEqual(result['routePreview']['blockedReason'], 'ordered')
        self.assertIn('dispatch.blocked_by_erp_route_preview', result['updated'])
        award.assert_not_awaited()
        upsert_dispatch.assert_not_awaited()

    async def test_dispatch_quote_returns_manual_review_without_dispatch_when_erp_preview_requires_it(self):
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        route_preview = PurchaseDecisionRoutePreviewModel(
            group_id=41,
            group_no='SG-41',
            route_status='manual_review',
            price_status='priced',
            route_reason='候选供应商已有完整价格，但缺少交期，需补齐后才能下单',
            should_dispatch_quote=False,
        )

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'split_group', 'sourceId': 41, 'sourceNo': 'SG-41'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_supplier_inputs',
                AsyncMock(return_value=[{'supplierId': 920216, 'supplierName': '钢料供应商A'}]),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.preview_group_route_services',
                AsyncMock(return_value=route_preview),
            ),
            patch.object(ProcurementAgentBuyerActionService, 'award_supplier_acceptance', AsyncMock()) as award,
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock()) as upsert_dispatch,
        ):
            result = await ProcurementAgentBuyerActionService.dispatch_quote(
                SimpleNamespace(),
                payload={'groupId': 41, 'supplierIds': [920216]},
                current_user=current_user,
            )

        self.assertTrue(result['manualReview'])
        self.assertEqual(result['routePreview']['routeStatus'], 'manual_review')
        self.assertIn('dispatch.manual_review_by_erp_route_preview', result['updated'])
        award.assert_not_awaited()
        upsert_dispatch.assert_not_awaited()

    async def test_dispatch_quote_enriches_split_group_payload_with_authoritative_quantities(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        route_preview = PurchaseDecisionRoutePreviewModel(
            group_id=41,
            group_no='SG-41',
            route_status='inquiry_required',
            price_status='unpriced',
            route_reason='无完整价格，需要询价',
            should_dispatch_quote=True,
        )
        group = SimpleNamespace(
            id=41,
            group_no='SG-41',
            request_id=1001,
            request_no='PR-1001',
            biz_type='hardware',
            mold_no='M-01',
            delivery_date=datetime(2026, 7, 16),
        )
        details = [
            SimpleNamespace(
                request_detail_id=11,
                material_no='M1',
                material_name='钣金件',
                specification='A01',
                material_mark=None,
                group_quantity=2,
            ),
            SimpleNamespace(
                request_detail_id=12,
                material_no='M2',
                material_name='定位块',
                specification='B02',
                material_mark=None,
                group_quantity=6,
            ),
        ]
        dispatch = SimpleNamespace(id=801)

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'split_group', 'sourceId': 41, 'sourceNo': 'SG-41'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_supplier_inputs',
                AsyncMock(return_value=[{'supplierId': 88, 'supplierName': '供应商A'}]),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.preview_group_route_services',
                AsyncMock(return_value=route_preview),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock(return_value=dispatch)) as upsert,
            patch.object(ProcurementAgentBuyerActionService, '_add_message', AsyncMock()) as add_message,
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.sync_group_inquiry_to_agent_services',
                AsyncMock(return_value={'notificationCount': 0}),
            ),
        ):
            result = await ProcurementAgentBuyerActionService.dispatch_quote(
                db,
                payload={'groupId': 41, 'supplierIds': [88], 'requestKey': 'agent-route:split:41:quote'},
                current_user=current_user,
            )

        self.assertEqual(result['dispatchIds'], [801])
        dispatch_payload = upsert.await_args.kwargs['payload']
        self.assertEqual([item['quantity'] for item in dispatch_payload['details']], [2, 6])
        self.assertEqual([item['groupQuantity'] for item in dispatch_payload['details']], [2, 6])
        self.assertEqual([item['qty'] for item in dispatch_payload['quoteScope']], [2, 6])
        self.assertEqual(dispatch_payload['details'][0]['requestDetailId'], 11)
        add_message.assert_awaited_once()
        self.assertEqual(add_message.await_args.args[2]['details'][1]['quantity'], 6)
        db.commit.assert_awaited_once()

    async def test_award_supplier_acceptance_closes_non_selected_dispatches(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        dispatch = SimpleNamespace(id=701)

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_award_supplier',
                AsyncMock(return_value={'supplierId': 88, 'supplierName': '中标供应商'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'purchase_order', 'sourceId': 200, 'sourceNo': 'PO-200'}),
            ),
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock(return_value=dispatch)),
            patch.object(ProcurementAgentBuyerActionService, '_add_message', AsyncMock()),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_close_loser_dispatches_after_award',
                AsyncMock(return_value=2),
            ) as close_losers,
        ):
            result = await ProcurementAgentBuyerActionService.award_supplier_acceptance(
                db,
                payload={'orderId': 200, 'supplierId': 88},
                current_user=current_user,
            )

        self.assertEqual(result['dispatchId'], 701)
        self.assertEqual(result['closedLoserDispatchCount'], 2)
        self.assertIn('dispatch.loser_closed', result['updated'])
        close_losers.assert_awaited_once()
        self.assertEqual(close_losers.await_args.kwargs['selected_supplier_id'], 88)
        db.commit.assert_awaited_once()

    async def test_award_supplier_acceptance_reuses_ordered_group_order(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=7, nick_name='采购员', user_name='buyer', admin=False, role=[]),
        )
        group = SimpleNamespace(
            id=41,
            group_status='ordered',
            order_id=300,
            supplier_id=88,
            supplier_name='中标供应商',
        )
        dispatch = SimpleNamespace(id=702)

        with (
            patch.object(ProcurementAgentBuyerActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.confirm_group_decision_services',
                AsyncMock(),
            ) as confirm_decision,
            patch(
                'module_admin.service.procurement_agent_buyer_action_service.PurchaseDecisionService.create_purchase_order_from_group_services',
                AsyncMock(),
            ) as create_order,
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_award_supplier',
                AsyncMock(return_value={'supplierId': 88, 'supplierName': '中标供应商'}),
            ),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_resolve_source',
                AsyncMock(return_value={'sourceType': 'split_group', 'sourceId': 41, 'sourceNo': None}),
            ),
            patch.object(ProcurementAgentBuyerActionService, '_order_no', AsyncMock(return_value='PO-300')),
            patch.object(ProcurementAgentBuyerActionService, '_upsert_dispatch', AsyncMock(return_value=dispatch)),
            patch.object(ProcurementAgentBuyerActionService, '_add_message', AsyncMock()),
            patch.object(
                ProcurementAgentBuyerActionService,
                '_close_loser_dispatches_after_award',
                AsyncMock(return_value=0),
            ),
        ):
            result = await ProcurementAgentBuyerActionService.award_supplier_acceptance(
                db,
                payload={'groupId': 41, 'supplierId': 88, 'createOrder': True},
                current_user=current_user,
            )

        self.assertEqual(result['orderId'], 300)
        confirm_decision.assert_not_awaited()
        create_order.assert_not_awaited()
        db.commit.assert_awaited_once()

    async def test_supplier_exception_creates_erp_delivery_exception_when_delivery_context_exists(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['supplier'],
            user=SimpleNamespace(
                user_id=9,
                nick_name='供应商用户',
                user_name='supplier',
                admin=False,
                partner_id=88,
                role=[],
            ),
        )
        payload = {
            'orderId': 200,
            'deliveryId': 31,
            'deliveryDetailId': 311,
            'exceptionType': 'delivery_delay',
            'exceptionQty': 2,
            'message': '物流延误，预计明天到',
        }
        delivery = SimpleNamespace(
            id=31,
            partner_id=88,
            partner_name='供应商A',
            purchase_order_id=200,
            purchase_order_no='PO-200',
        )
        delivery_detail = SimpleNamespace(
            id=311,
            delivery_id=31,
            purchase_order_id=200,
            purchase_order_no='PO-200',
            purchase_order_detail_id=418,
            material_id=1,
            material_no='M1',
            material_name='材料1',
        )
        created_exception = SimpleNamespace(id=7001)

        with (
            patch.object(ProcurementAgentSupplierActionService, '_assert_supplier_payload_scope', AsyncMock()),
            patch(
                'module_admin.service.procurement_agent_supplier_action_service.ProcurementAgentCallbackService.handle_callback',
                AsyncMock(return_value={'updated': ['dispatch.followup_exception']}),
            ),
            patch(
                'module_admin.service.procurement_agent_supplier_action_service.PurchaseSupplierDeliveryDao.get_by_id',
                AsyncMock(return_value=delivery),
            ),
            patch(
                'module_admin.service.procurement_agent_supplier_action_service.PurchaseSupplierDeliveryDetailDao.get_by_id',
                AsyncMock(return_value=delivery_detail),
            ),
            patch(
                'module_admin.service.procurement_agent_supplier_action_service.PurchaseSupplierDeliveryExceptionDao.add',
                AsyncMock(return_value=created_exception),
            ) as add_exception,
        ):
            result = await ProcurementAgentSupplierActionService.supplier_exception(
                db,
                payload=payload,
                current_user=current_user,
            )

        self.assertEqual(result['erpExceptionId'], 7001)
        self.assertIn('dispatch.followup_exception', result['updated'])
        self.assertIn('delivery_exception.created', result['updated'])
        exception_model = add_exception.await_args.args[1]
        self.assertEqual(exception_model.delivery_id, 31)
        self.assertEqual(exception_model.delivery_detail_id, 311)
        self.assertEqual(exception_model.purchase_order_id, 200)
        self.assertEqual(exception_model.purchase_order_detail_id, 418)
        self.assertEqual(exception_model.partner_id, 88)
        self.assertEqual(exception_model.exception_type, 'delivery_delay')
        self.assertEqual(exception_model.exception_qty, 2)
        self.assertEqual(exception_model.remark, '物流延误，预计明天到')
        db.commit.assert_awaited_once()

    async def test_supplier_reply_ship_order_creates_erp_delivery_and_marks_dispatch_shipped(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['supplier'],
            user=SimpleNamespace(
                user_id=9,
                nick_name='供应商用户',
                user_name='supplier',
                admin=False,
                partner_id=88,
                role=[],
            ),
        )
        dispatch = SimpleNamespace(
            id=601,
            source_type='purchase_order',
            source_id=200,
            supplier_id=88,
            external_session_id='session-601',
            stage='accept',
            status='accepted',
            reply=None,
            closed_at=datetime(2026, 6, 10),
            closed_reason='已接单',
        )
        payload = {
            'replyType': 'ship_order',
            'dispatchId': 601,
            'orderId': 200,
            'logisticsNo': 'SF123456',
            'expectedArrivalTime': '2026-06-13',
            'receiveMode': 'company_warehouse',
            'detailList': [
                {
                    'purchaseOrderDetailId': 418,
                    'deliveryQty': 3,
                    'remark': '先发一批',
                }
            ],
        }
        created_delivery = SimpleNamespace(id=31, delivery_no='PSD202606100001')

        with (
            patch.object(ProcurementAgentSupplierActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentSupplierActionService,
                '_resolve_dispatch_for_supplier',
                AsyncMock(return_value=dispatch),
            ),
            patch(
                'module_admin.service.procurement_agent_supplier_action_service.PurchaseSupplierDeliveryService.add_delivery_services',
                AsyncMock(return_value=created_delivery),
            ) as add_delivery,
            patch.object(ProcurementAgentSupplierActionService, '_add_message', AsyncMock()) as add_message,
        ):
            result = await ProcurementAgentSupplierActionService.supplier_reply(
                db,
                payload=payload,
                current_user=current_user,
            )

        self.assertEqual(result['replyType'], 'ship_order')
        self.assertEqual(result['deliveryId'], 31)
        self.assertEqual(result['deliveryNo'], 'PSD202606100001')
        self.assertIn('delivery.shipping', result['updated'])
        self.assertIn('message_center.warehouse_delivery_notice', result['updated'])
        self.assertEqual(dispatch.stage, 'followup')
        self.assertEqual(dispatch.status, 'shipped')
        self.assertEqual(dispatch.reply['deliveryId'], 31)
        self.assertIsNone(dispatch.closed_at)
        self.assertIsNone(dispatch.closed_reason)

        add_delivery.assert_awaited_once()
        delivery_model = add_delivery.await_args.args[1]
        self.assertEqual(delivery_model.purchase_order_id, 200)
        self.assertEqual(delivery_model.logistics_no, 'SF123456')
        self.assertEqual(delivery_model.receive_mode, 'company_warehouse')
        self.assertEqual(len(delivery_model.detail_list), 1)
        self.assertEqual(delivery_model.detail_list[0].purchase_order_detail_id, 418)
        self.assertEqual(delivery_model.detail_list[0].delivery_qty, 3)
        self.assertEqual(add_delivery.await_args.args[2], 88)
        self.assertEqual(add_delivery.await_args.args[3], 9)
        add_message.assert_awaited_once()
        self.assertEqual(add_message.await_args.kwargs['event_type'], 'supplier_order_shipped')
        db.commit.assert_awaited_once()

    async def test_supplier_quote_reply_resolves_split_group_dispatch_without_dispatch_id(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['supplier'],
            user=SimpleNamespace(
                user_id=9,
                nick_name='供应商用户',
                user_name='supplier',
                admin=False,
                partner_id=88,
                role=[],
            ),
        )
        dispatch = SimpleNamespace(
            id=602,
            source_type='split_group',
            source_id=41,
            supplier_id=88,
            external_session_id='session-602',
            payload={'requiredDeliveryDate': '2026-06-30'},
            stage='quote',
            status='quote_pending',
            reply=None,
            replied_at=None,
            submitted_to_erp_at=None,
            updated_by=None,
            updated_at=None,
        )
        payload = {
            'replyType': 'quote_submit',
            'sourceType': 'split_group',
            'groupId': 41,
            'finalConfirmedPrice': 50,
            'linePrices': [{'detailIndex': 1, 'quotedPrice': 50}],
            'remark': '供应商报价',
        }

        with (
            patch.object(ProcurementAgentSupplierActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentSupplierActionService,
                '_resolve_split_group_quote_dispatch_for_supplier',
                AsyncMock(return_value=dispatch),
            ) as resolve_split_group,
            patch.object(ProcurementAgentSupplierActionService, '_add_message', AsyncMock()) as add_message,
        ):
            result = await ProcurementAgentSupplierActionService.supplier_reply(
                db,
                payload=payload,
                current_user=current_user,
            )

        self.assertEqual(result['dispatchId'], 602)
        self.assertEqual(result['replyType'], 'quote_submit')
        self.assertIn('dispatch.quote_replied', result['updated'])
        self.assertEqual(dispatch.status, 'quote_replied')
        self.assertEqual(dispatch.reply['finalConfirmedPrice'], 50)
        self.assertEqual(dispatch.reply['deliveryDate'], '2026-06-30')
        resolve_split_group.assert_awaited_once()
        self.assertEqual(resolve_split_group.await_args.kwargs['partner_id'], 88)
        self.assertEqual(resolve_split_group.await_args.kwargs['group_id'], 41)
        add_message.assert_awaited_once()
        db.commit.assert_awaited_once()

    async def test_supplier_quote_reply_keeps_supplier_delivery_before_fallback(self):
        db = SimpleNamespace(commit=AsyncMock())
        current_user = SimpleNamespace(
            roles=['supplier'],
            user=SimpleNamespace(
                user_id=9,
                nick_name='供应商用户',
                user_name='supplier',
                admin=False,
                partner_id=88,
                role=[],
            ),
        )
        dispatch = SimpleNamespace(
            id=603,
            source_type='split_group',
            source_id=41,
            supplier_id=88,
            external_session_id='session-603',
            payload={'requiredDeliveryDate': '2026-06-30'},
            stage='quote',
            status='quote_pending',
            reply=None,
            replied_at=None,
            submitted_to_erp_at=None,
            updated_by=None,
            updated_at=None,
        )
        payload = {
            'replyType': 'quote_submit',
            'sourceType': 'split_group',
            'groupId': 41,
            'finalConfirmedPrice': 50,
            'deliveryDate': '2026-07-05',
            'linePrices': [{'detailIndex': 1, 'quotedPrice': 50}],
        }

        with (
            patch.object(ProcurementAgentSupplierActionService, '_duplicate_result', AsyncMock(return_value=None)),
            patch.object(
                ProcurementAgentSupplierActionService,
                '_resolve_split_group_quote_dispatch_for_supplier',
                AsyncMock(return_value=dispatch),
            ),
            patch.object(ProcurementAgentSupplierActionService, '_add_message', AsyncMock()),
        ):
            await ProcurementAgentSupplierActionService.supplier_reply(
                db,
                payload=payload,
                current_user=current_user,
            )

        self.assertEqual(dispatch.reply['deliveryDate'], '2026-07-05')

    async def test_supplier_accept_recovers_purchase_order_dispatch_from_nested_item_key(self):
        db = SimpleNamespace(execute=AsyncMock(return_value=_ScalarResult(None)))
        recovered = SimpleNamespace(id=604, source_type='purchase_order', source_id=200, supplier_id=88)
        payload = {
            'replyType': 'accept_order',
            'payload': {
                'erpExecutionItem': {
                    'itemKey': 'order:200',
                    'orderNo': 'PO-200',
                }
            },
        }

        with patch.object(
            ProcurementAgentSupplierActionService,
            '_recover_purchase_order_dispatch_for_supplier',
            AsyncMock(return_value=recovered),
        ) as recover:
            result = await ProcurementAgentSupplierActionService._resolve_dispatch_for_supplier(
                db,
                payload,
                partner_id=88,
            )

        self.assertIs(result, recovered)
        recover.assert_awaited_once()
        self.assertEqual(recover.await_args.kwargs['order_id'], 200)
        self.assertEqual(recover.await_args.kwargs['partner_id'], 88)

    async def test_supplier_accept_recovers_purchase_order_dispatch_from_order_no(self):
        db = SimpleNamespace(execute=AsyncMock(return_value=_ScalarResult(None)))
        recovered = SimpleNamespace(id=605, source_type='purchase_order', source_id=201, supplier_id=88)
        payload = {
            'replyType': 'accept_order',
            'reply': {
                'orderNo': 'PO-201',
            },
        }

        with (
            patch(
                'module_admin.service.procurement_agent_action_support_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=SimpleNamespace(id=201, partner_id=88)),
            ) as find_order,
            patch.object(
                ProcurementAgentSupplierActionService,
                '_recover_purchase_order_dispatch_for_supplier',
                AsyncMock(return_value=recovered),
            ) as recover,
        ):
            result = await ProcurementAgentSupplierActionService._resolve_dispatch_for_supplier(
                db,
                payload,
                partner_id=88,
            )

        self.assertIs(result, recovered)
        find_order.assert_awaited_once()
        self.assertEqual(find_order.await_args.args[1], 'PO-201')
        recover.assert_awaited_once()
        self.assertEqual(recover.await_args.kwargs['order_id'], 201)

    def test_supplier_reply_type_infers_ship_order_from_shipped_payload(self):
        payload = {
            'orderId': 200,
            'shipped': True,
            'detailList': [
                {
                    'purchaseOrderDetailId': 418,
                    'deliveryQty': 1,
                }
            ],
        }

        self.assertEqual(ProcurementAgentActionService._supplier_reply_type(payload), 'ship_order')

    def test_delivery_model_from_supplier_reply_accepts_nested_delivery_payload(self):
        model = ProcurementAgentActionService._delivery_model_from_supplier_reply(
            {
                'reply': {
                    'delivery': {
                        'logisticsNo': 'JD001',
                        'expectedArrivalTime': '2026-06-14',
                        'receiveMode': 'company_warehouse',
                        'detailList': [
                            {
                                'orderDetailId': 501,
                                'shipQty': '2.5',
                            }
                        ],
                    }
                }
            },
            order_id=200,
        )

        self.assertEqual(model.purchase_order_id, 200)
        self.assertEqual(model.logistics_no, 'JD001')
        self.assertEqual(model.detail_list[0].purchase_order_detail_id, 501)
        self.assertEqual(model.detail_list[0].delivery_qty, 2.5)

    def test_supplier_delivery_payload_helper_extracts_nested_delivery_date(self):
        self.assertEqual(
            procurement_agent_supplier_delivery_payloads.payload_delivery_text(
                {'erpPayload': {'order': {'expected_date': '2026-06-20'}}}
            ),
            '2026-06-20',
        )

    def test_supplier_delivery_payload_helper_removes_agent_only_delivery_fields(self):
        payload = {
            'deliveryDate': '2026-06-20',
            'delivery_days': 3,
            'expectedDate': '2026-06-21',
            'logisticsNo': 'SF1',
        }

        procurement_agent_supplier_delivery_payloads.remove_delivery_fields(payload)

        self.assertEqual(payload, {'logisticsNo': 'SF1'})

    def test_supplier_delivery_payload_helper_builds_nested_delivery_model(self):
        model = procurement_agent_supplier_delivery_payloads.delivery_model_from_supplier_reply(
            {
                'reply': {
                    'delivery': {
                        'logisticsNo': 'JD001',
                        'expectedArrivalTime': '2026-06-14',
                        'detailList': [{'orderDetailId': 501, 'shipQty': '2.5'}],
                    }
                }
            },
            order_id=200,
            default_receive_mode='company_warehouse',
        )

        self.assertEqual(model.purchase_order_id, 200)
        self.assertEqual(model.receive_mode, 'company_warehouse')
        self.assertEqual(model.logistics_no, 'JD001')
        self.assertEqual(model.detail_list[0].purchase_order_detail_id, 501)
        self.assertEqual(model.detail_list[0].delivery_qty, 2.5)


if __name__ == '__main__':
    unittest.main()
