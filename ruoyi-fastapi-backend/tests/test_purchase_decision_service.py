import json
import sys
import types
import unittest
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.exc import MissingGreenlet
from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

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

from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionHardwareQuoteSubmitModel,
)
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateItemModel
from module_admin.service.purchase_decision_candidate_service import PurchaseDecisionCandidateService
from module_admin.service.purchase_decision_confirm_service import PurchaseDecisionConfirmService
from module_admin.service.purchase_decision_inquiry_service import PurchaseDecisionInquiryService
from module_admin.service.purchase_decision_order_service import PurchaseDecisionOrderService
from module_admin.service.purchase_decision_read_model_service import PurchaseDecisionReadModelService
from module_admin.service.purchase_decision_route_preview_service import PurchaseDecisionRoutePreviewService
from module_admin.service.purchase_decision_service import PurchaseDecisionService


class _FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeDbResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return _FakeScalarResult(self._rows)


class PurchaseDecisionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_derive_order_no_from_group_no_keeps_numeric_segment(self):
        self.assertEqual(
            PurchaseDecisionService.derive_order_no_from_group_no('PG20260605030'),
            'PO20260605030',
        )

    def test_candidate_logic_is_owned_by_candidate_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        candidate_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_candidate_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseDecisionCandidateService.get_or_rebuild_group_candidates', decision_service)
        for marker in [
            'class PurchaseDecisionCandidateService:',
            'async def get_or_rebuild_group_candidates',
            'async def build_hardware_price_candidate_payloads',
            'def build_group_candidate_models',
            'async def build_candidate_quote_status_map',
            'def sort_steel_candidate_priority',
            'def localize_pricing_remark',
            'async def apply_supplier_category_config_priority',
        ]:
            self.assertIn(marker, candidate_service)

        for marker in [
            'config_order_map = {}',
            "'source_type': 'hardware_price'",
            'PurchaseDecisionGroupCandidateModel.model_validate(item).model_dump()',
            "def quote_status_payload(",
            "label = '已截单/已报价未中标'",
            "label = '已中标'",
            "price_source_label='当前有效价'",
            "price_source_label='本次报价'",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, candidate_service)

    def test_pricing_remark_localization_can_be_called_from_decision_service(self):
        result = PurchaseDecisionService._localize_pricing_remark(
            'Hardware price matched during split; pending manual supplier decision'
        )

        self.assertTrue(result)
        self.assertNotEqual(result, 'Hardware price matched during split; pending manual supplier decision')
        self.assertIsNone(PurchaseDecisionService._localize_pricing_remark(None))

    def test_group_pricing_logic_is_owned_by_candidate_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        candidate_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_candidate_service.py'
        ).read_text(encoding='utf-8')
        pricing_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_pricing_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseDecisionCandidateService.resolve_group_pricing', decision_service)
        self.assertIn('PurchaseDecisionPricingService.resolve_group_pricing', candidate_service)
        for marker in [
            'class PurchaseDecisionPricingService:',
            'async def resolve_group_pricing',
            'should_preview_hardware_supplier_price',
            'should_lookup_steel_price',
            '_load_active_hardware_price_rows',
            "group_total_amount': round(total_amount, 2)",
        ]:
            self.assertIn(marker, pricing_service)

        for marker in [
            'should_preview_hardware_supplier_price',
            'should_lookup_steel_price',
            "group_total_amount': round(total_amount, 2)",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertNotIn(marker, candidate_service)

    def test_decision_read_model_logic_is_owned_by_read_model_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        read_model_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_read_model_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDecisionReadModelService.list_group_rows_services',
            'PurchaseDecisionReadModelService.get_group_detail_services',
            'async def confirm_group_decision_services',
            'async def create_purchase_order_from_group_services',
        ]:
            self.assertIn(marker, decision_service)

        for marker in [
            'class PurchaseDecisionReadModelService:',
            'async def list_group_rows_services',
            'async def get_group_detail_services',
            'PurchaseDecisionRowModel(',
            'PurchaseDecisionDetailModel(',
            'PurchaseSupplierAiConversationService.sync_pending_decision_ai_orders_services',
        ]:
            self.assertIn(marker, read_model_service)

        for marker in [
            'PurchaseDecisionRowModel(',
            'PurchaseDecisionDetailModel(',
            'PurchaseSupplierAiConversationService.sync_pending_decision_ai_orders_services',
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, read_model_service)

    def test_receive_site_priority_logic_is_owned_by_receive_site_priority_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        candidate_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_candidate_service.py'
        ).read_text(encoding='utf-8')
        priority_service = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'purchase_decision_candidate_receive_site_priority_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseDecisionCandidateService.apply_receive_site_priority', decision_service)
        self.assertIn(
            'PurchaseDecisionCandidateReceiveSitePriorityService.apply_receive_site_priority',
            candidate_service,
        )
        for marker in [
            'class PurchaseDecisionCandidateReceiveSitePriorityService:',
            'def calculate_geo_rank_score',
            'supplier_receive_site_priority_dao.list_by_receive_site_and_suppliers',
            'receive_site_dao.get_by_id',
            'partner_dao.list_partners_by_ids',
            "ranking_reason'] = 'receive_site_priority'",
        ]:
            self.assertIn(marker, priority_service)

        for marker in [
            'SupplierReceiveSitePriorityDao.list_by_receive_site_and_suppliers',
            'ReceiveSiteDao.get_by_id',
            'PartnerDao.list_partners_by_ids',
            'geo_rank, geo_reason =',
        ]:
            self.assertNotIn(marker, candidate_service)
        for marker in [
            'supplier_receive_site_priority_dao.list_by_receive_site_and_suppliers',
            'receive_site_dao.get_by_id',
            'partner_dao.list_partners_by_ids',
            'geo_rank, geo_reason =',
        ]:
            self.assertIn(marker, priority_service)

    def test_idle_decision_logic_is_owned_by_idle_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        idle_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_idle_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDecisionIdleService.load_active_idle_decision_map',
            'PurchaseDecisionIdleService.apply_idle_decisions_to_group_details',
            'PurchaseDecisionIdleService.finalize_idle_decisions_for_order',
        ]:
            self.assertIn(marker, decision_service)

        for marker in [
            'class PurchaseDecisionIdleService:',
            'async def load_active_idle_decision_map',
            'def apply_idle_decisions_to_group_details',
            'async def finalize_idle_decisions_for_order',
            'PurchaseRequestDetailScrapDecisionDao',
            'ScrapInventoryDao',
            'ScrapInventoryFlowDao',
        ]:
            self.assertIn(marker, idle_service)

        for marker in [
            'order_quantity = round(max(original_quantity - idle_quantity, 0), 3)',
            "raise ValueError('闲置库存不存在，不能生成采购订单')",
            "flow_type='use'",
            "'reserved_quantity': after_reserved",
            "'status': 'used'",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, idle_service)

    def test_supplier_inquiry_logic_is_owned_by_inquiry_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        inquiry_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_inquiry_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDecisionInquiryService.send_supplier_inquiry_services',
            'PurchaseDecisionInquiryService.send_group_inquiry_services',
            'PurchaseDecisionInquiryService.date_value',
            'PurchaseDecisionInquiryService.build_supplier_inquiry_scope',
        ]:
            self.assertIn(marker, decision_service)

        for marker in [
            'class PurchaseDecisionInquiryService:',
            'async def send_supplier_inquiry_services',
            'async def send_group_inquiry_services',
            'def build_supplier_inquiry_scope',
            'PurchaseSupplierAiDispatch',
            'EntrustOutsourceRequest',
            'EntrustInvitation',
            'ProcurePriceDao',
            'PurchaseRequestSplitGroupDao',
        ]:
            self.assertIn(marker, inquiry_service)

        for marker in [
            "raise ValueError('只有五金拆单组支持供应商询价')",
            "title = f'采购询价信息 - {group_no}'",
            "customer_name='采购'",
            "status='sent'",
            "'pricing_mode': 'detail_sum'",
            "'purchase_group_no': group_snapshot.get('group_no')",
            "source_type='split_group'",
            "status='quote_pending'",
            "'pricing_remark': '已按 ERP 候选供应商发布询价，等待供应商报价'",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, inquiry_service)

    def test_group_inquiry_no_longer_pushes_agent_order_projection(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        decision_controller = (
            BACKEND_ROOT / 'module_admin' / 'controller' / 'purchase_decision_controller.py'
        ).read_text(encoding='utf-8')

        self.assertNotIn('ProcurementAiAdapter.push_decision_group_task', decision_service)
        self.assertNotIn('from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter', decision_service)
        self.assertNotIn('ProcurementAiAdapter.push_decision_group_task', decision_controller)
        self.assertNotIn('from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter', decision_controller)
        self.assertIn("'reason': 'agent_order_projection_deleted'", decision_service)

    def test_group_inquiry_dispatch_payload_is_json_serializable_with_decimal_details(self):
        group_snapshot = {
            'id': 740,
            'group_no': 'PG20260624022',
            'request_id': 496,
            'request_no': 'PR20260624191450',
            'biz_type': 'hardware_standard',
            'mold_no': 'M250238-P4',
            'receive_site_id': None,
            'receive_site_name': None,
        }
        details = [
            {
                'request_detail_id': 576,
                'material_no': 'M250238-P4-A01',
                'material_name': '顶料销',
                'specification': 'M250238-P4-A01',
                'material_mark': None,
                'group_quantity': Decimal('1.000'),
                'weight': Decimal('0.250'),
                'unit_price': Decimal('37.00'),
                'total_price': Decimal('37.00'),
            }
        ]
        candidate = SimpleNamespace(partner_id=920208, partner_name='青岛邓澳模具制造有限公司', rank_no=1)
        scope_json = PurchaseDecisionInquiryService.build_supplier_inquiry_scope(
            group_snapshot,
            details,
            decision_service=PurchaseDecisionService,
        )

        payload = PurchaseDecisionInquiryService.build_group_dispatch_payload(
            group_snapshot,
            details,
            candidate=candidate,
            scope_json=scope_json,
            deadline=datetime(2026, 7, 9),
        )

        json.dumps(payload, ensure_ascii=False)
        self.assertEqual(payload['sourceType'], 'split_group')
        self.assertEqual(payload['externalOrderId'], '740')
        self.assertEqual(payload['groupId'], 740)
        self.assertEqual(payload['details'][0]['quantity'], 1.0)
        self.assertEqual(payload['details'][0]['weight'], 0.25)
        self.assertEqual(payload['quoteScope'][0]['unit_price'], 37.0)
        self.assertEqual(payload['requiredDeliveryDate'], '2026-07-09T00:00:00')

    async def test_candidate_quote_status_keeps_closed_quoted_supplier_as_not_awarded(self):
        db = SimpleNamespace(
            execute=AsyncMock(
                return_value=_FakeDbResult(
                    [
                        SimpleNamespace(
                            id=10,
                            supplier_id=1,
                            status='quote_replied',
                            replied_at=datetime(2026, 6, 26, 10, 0, 0),
                            deadline_at=datetime(2026, 6, 27, 10, 0, 0),
                            reply={'finalConfirmedPrice': 56},
                        ),
                        SimpleNamespace(
                            id=11,
                            supplier_id=2,
                            status='closed',
                            replied_at=datetime(2026, 6, 26, 10, 1, 0),
                            deadline_at=datetime(2026, 6, 27, 10, 0, 0),
                            reply={'finalConfirmedPrice': 72},
                        ),
                        SimpleNamespace(
                            id=12,
                            supplier_id=3,
                            status='closed',
                            replied_at=None,
                            deadline_at=datetime(2026, 6, 27, 10, 0, 0),
                            reply={'linePrices': [{'quotedPrice': 64}]},
                        ),
                    ]
                )
            )
        )
        group = SimpleNamespace(id=740, supplier_id=1, group_status='decision_confirmed')
        candidates = [
            SimpleNamespace(partner_id=1, status='selected'),
            SimpleNamespace(partner_id=2, status='pending'),
            SimpleNamespace(partner_id=3, status='pending'),
        ]

        with patch.object(
            PurchaseDecisionCandidateService,
            'resolve_group_pricing',
            AsyncMock(return_value={'group_total_amount': None}),
        ):
            result = await PurchaseDecisionCandidateService.build_candidate_quote_status_map(
                db,
                group=group,
                details=[],
                candidates=candidates,
            )

        self.assertEqual(result[1]['quote_status'], 'awarded_quote')
        self.assertEqual(result[1]['quote_status_label'], '已中标')
        self.assertEqual(result[1]['price_source_label'], '本次报价')
        self.assertEqual(result[2]['quote_status'], 'closed_quoted_not_awarded')
        self.assertEqual(result[2]['quote_status_label'], '已截单/已报价未中标')
        self.assertEqual(result[2]['price_source_label'], '本次报价')
        self.assertEqual(result[3]['quote_status_label'], '已截单/已报价未中标')
        self.assertEqual(result[1]['quoted_supplier_count'], 3)

    async def test_route_preview_direct_award_selects_lowest_priced_supplier(self):
        class _RoutePreviewDecisionService:
            @staticmethod
            def _snapshot_group(group):
                return dict(group)

            @staticmethod
            def _normalize_group_status(group_snapshot):
                return group_snapshot.get('group_status')

            @staticmethod
            def _clean_text(value):
                text = str(value or '').strip()
                return text or None

            @staticmethod
            def _snapshot_group_details(details):
                return [dict(item) for item in details]

            @staticmethod
            async def _get_or_rebuild_group_candidates(_db, _group_id, _group_snapshot, _details):
                return [
                    SimpleNamespace(partner_id=101, partner_name='High Price Supplier', rank_no=1),
                    SimpleNamespace(partner_id=202, partner_name='Low Price Supplier', rank_no=2),
                ]

            @staticmethod
            def _build_group_candidate_models(candidates, _group_snapshot):
                return candidates

            @staticmethod
            def _route_candidate_supplier_id(candidate):
                return int(candidate.partner_id)

            @staticmethod
            def _route_supplier_name(candidate):
                return candidate.partner_name

            @staticmethod
            def _get_group_value(candidate, field_name, default=None):
                return getattr(candidate, field_name, default)

            @staticmethod
            async def _resolve_group_pricing(_db, _group_snapshot, _details, preview_supplier_id=None):
                price = 120 if int(preview_supplier_id) == 101 else 90
                return {
                    'detail_rows': [{'request_detail_id': 1, 'unit_price': price, 'total_price': price}],
                    'group_total_amount': price,
                }

            @staticmethod
            async def _resolve_group_delivery_date(_db, _group_snapshot):
                return datetime(2026, 7, 15)

            @staticmethod
            def _default_pricing_mode(_biz_type):
                return 'hardware_price'

            @staticmethod
            def _get_detail_value(item, field_name, default=None):
                return item.get(field_name, default)

        with (
            patch(
                'module_admin.service.purchase_decision_route_preview_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(
                    return_value={
                        'id': 77,
                        'group_no': 'PG20260630077',
                        'group_status': 'pending_supplier_confirm',
                        'biz_type': 'hardware_standard',
                    }
                ),
            ),
            patch(
                'module_admin.service.purchase_decision_route_preview_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[{'request_detail_id': 1, 'group_quantity': 1}]),
            ),
        ):
            result = await PurchaseDecisionRoutePreviewService.preview_group_route_services(
                SimpleNamespace(),
                group_id=77,
                supplier_ids=[101, 202],
                decision_service=_RoutePreviewDecisionService,
            )

        self.assertEqual(result.route_status, 'direct_award')
        self.assertEqual(result.recommended_supplier_id, 202)
        self.assertEqual(result.final_confirmed_price, 90)
        self.assertEqual(result.decision_payload['supplierId'], 202)

    def test_hardware_quote_logic_is_owned_by_hardware_quote_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        quote_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_hardware_quote_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn(
            'PurchaseDecisionHardwareQuoteService.submit_hardware_quote_for_approval_services',
            decision_service,
        )
        for marker in [
            'class PurchaseDecisionHardwareQuoteService:',
            'async def submit_hardware_quote_for_approval_services',
            'add_hardware_price',
            'add_price_approval',
            'GROUP_STATUS_PENDING_PRICING_CONFIRM',
        ]:
            self.assertIn(marker, quote_service)

        for marker in [
            "raise ValueError('只有五金拆单组支持提交报价审批')",
            "source_type='split_group_quote'",
            "price_type='hardware'",
            "'pricing_mode': 'hardware_quote'",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, quote_service)

    def test_purchase_order_creation_logic_is_owned_by_order_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_order_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseDecisionOrderService.create_purchase_order_from_group_services', decision_service)
        for marker in [
            'class PurchaseDecisionOrderService:',
            'async def create_purchase_order_from_group_services',
            'get_group_by_id_for_update',
            'create_purchase_orders_from_workbench_groups_services',
            'mark_group_ordered',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            "raise ValueError('当前分组尚未完成采购决策，不能生成采购订单')",
            "'receive_party_type': 'company'",
            'sync_tracking_for_request_details',
            'refresh_purchase_request_flow_fields',
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, order_service)

    def test_group_snapshot_logic_is_owned_by_group_snapshot_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        snapshot_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_group_snapshot_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDecisionGroupSnapshotService.snapshot_group',
            'PurchaseDecisionGroupSnapshotService.snapshot_group_details',
            'PurchaseDecisionGroupSnapshotService.normalize_group_status',
            'PurchaseDecisionGroupSnapshotService.default_pricing_mode',
        ]:
            self.assertIn(marker, decision_service)

        for marker in [
            'class PurchaseDecisionGroupSnapshotService:',
            'def snapshot_group',
            'def snapshot_group_details',
            'def normalize_group_status',
            'def existing_order_batch_result',
            'DEFAULT_FACTORY_RECEIVE_SITE',
        ]:
            self.assertIn(marker, snapshot_service)

        for marker in [
            "snapshot_fields = (",
            "return f'PO{value[2:]}'",
            "return 'weight_based'",
            "return 'detail_sum'",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, snapshot_service)

    def test_decision_confirm_logic_is_owned_by_confirm_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        confirm_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_confirm_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDecisionConfirmService.confirm_group_decision_services',
            'PurchaseDecisionConfirmService.resolve_confirmed_supplier',
        ]:
            self.assertIn(marker, decision_service)

        for marker in [
            'class PurchaseDecisionConfirmService:',
            'async def resolve_confirmed_supplier',
            'async def confirm_group_decision_services',
            'UnifiedProcurementFlowService.build_group_flow_fields',
            'PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
            'PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
        ]:
            self.assertIn(marker, confirm_service)

        for marker in [
            "raise ValueError('采购决策已完成，不支持再次确认')",
            'UnifiedProcurementFlowService.build_group_flow_fields',
            'PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, group_id, supplier_id)',
            "'decision_confirmed_by': operator_id",
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, confirm_service)

    async def test_confirm_group_decision_delegates_to_confirm_service_with_facade(self):
        payload = PurchaseDecisionConfirmModel(
            supplier_id=920205,
            delivery_date=datetime(2026, 6, 20),
            pricing_mode='system_price',
            final_confirmed_price=12.5,
        )
        expected = SimpleNamespace(group_id=1)

        with patch.object(
            PurchaseDecisionConfirmService,
            'confirm_group_decision_services',
            AsyncMock(return_value=expected),
        ) as confirm_group:
            result = await PurchaseDecisionService.confirm_group_decision_services(
                SimpleNamespace(),
                group_id=1,
                payload=payload,
                operator_id=7,
                operator_name='buyer',
            )

        self.assertIs(result, expected)
        confirm_group.assert_awaited_once()
        self.assertEqual(confirm_group.await_args.kwargs['group_id'], 1)
        self.assertIs(confirm_group.await_args.kwargs['payload'], payload)
        self.assertEqual(confirm_group.await_args.kwargs['operator_id'], 7)
        self.assertEqual(confirm_group.await_args.kwargs['operator_name'], 'buyer')
        self.assertIs(confirm_group.await_args.kwargs['decision_service'], PurchaseDecisionService)

    @staticmethod
    def _group_candidate_payload(
        *,
        request_id: int = 66,
        split_group_id: int = 37,
        group_uid: str = 'MS-66-37',
        biz_type: str = 'steel_plate',
        category_name: str = '零件',
        partner_id: int,
        partner_name: str,
        rank_no: int = 1,
        total_score: float = 0,
        source_type: str = 'match_rule',
        match_reason: str = 'match_rule',
        detail_ids: list[int] | None = None,
    ) -> dict:
        return {
            'request_id': request_id,
            'split_group_id': split_group_id,
            'group_uid': group_uid,
            'biz_type': biz_type,
            'category_name': category_name,
            'partner_id': partner_id,
            'partner_name': partner_name,
            'rank_no': rank_no,
            'match_score': 0,
            'price_score': 0,
            'delivery_score': 0,
            'quality_score': 0,
            'cooperation_score': 0,
            'total_score': total_score,
            'price': None,
            'status': 'pending',
            'source_type': source_type,
            'match_rule_id': None,
            'match_reason': match_reason,
            'metadata': {'detailIds': detail_ids or []},
            'created_by': None,
            'updated_by': None,
        }

    @classmethod
    def _group_candidate_payloads_from_candidates(
        cls,
        *,
        request_id: int,
        split_group_id: int,
        group_uid: str,
        biz_type: str,
        category_name: str,
        candidates: list,
        detail_ids: list[int],
    ) -> list[dict]:
        return [
            cls._group_candidate_payload(
                request_id=request_id,
                split_group_id=split_group_id,
                group_uid=group_uid,
                biz_type=biz_type,
                category_name=category_name,
                partner_id=int(getattr(candidate, 'partner_id')),
                partner_name=getattr(candidate, 'partner_name', None),
                rank_no=int(getattr(candidate, 'rank_no', index) or index),
                total_score=float(getattr(candidate, 'total_score', 0) or 0),
                source_type=getattr(candidate, 'source_type', 'match_rule'),
                match_reason=getattr(candidate, 'match_reason', None),
                detail_ids=detail_ids,
            )
            for index, candidate in enumerate(candidates, start=1)
        ]

    def test_normalize_group_status_does_not_auto_confirm_from_price_and_delivery(self):
        group = {
            'group_status': 'pending_supplier_confirm',
            'final_confirmed_price': 25,
            'delivery_date': datetime(2026, 5, 1, 8, 0, 0),
        }

        self.assertEqual(
            PurchaseDecisionService._normalize_group_status(group),
            'pending_supplier_confirm',
        )

    def test_sort_supplier_category_configs_puts_null_priority_after_ranked_items(self):
        rows = [
            SimpleNamespace(supplier_id=2, enabled=1, priority_no=None),
            SimpleNamespace(supplier_id=3, enabled=1, priority_no=2),
            SimpleNamespace(supplier_id=1, enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=4, enabled=0, priority_no=1),
        ]

        result = PurchaseDecisionService._sort_supplier_category_configs(rows)

        self.assertEqual([item.supplier_id for item in result], [1, 3, 2])

    def test_purchase_order_batch_create_item_allows_missing_mold_id(self):
        item = PurchaseOrderBatchCreateItemModel(
            orderId=1,
            orderNo='PO20260519001',
            supplierId=920209,
            moldId=None,
            moldNo='M260013-P3',
            requestIds=[70],
            requestNos=['PR20260515082106'],
        )

        self.assertIsNone(item.mold_id)
        self.assertEqual(item.mold_no, 'M260013-P3')

    async def test_rebuild_group_candidates_uses_group_builder_without_detail_candidates(self):
        group = SimpleNamespace(id=98, request_id=78, group_uid="MS-78-98", biz_type="steel_plate", category_name="mold-base")
        details = [SimpleNamespace(request_detail_id=1044), SimpleNamespace(request_detail_id=1045)]
        payloads = [
            {
                "request_id": 78,
                "split_group_id": 98,
                "group_uid": "MS-78-98",
                "biz_type": "steel_plate",
                "category_name": "mold-base",
                "partner_id": 920208,
                "partner_name": "Kebo",
                "rank_no": 1,
                "match_score": 0,
                "price_score": 0,
                "delivery_score": 0,
                "quality_score": 0,
                "cooperation_score": 0,
                "total_score": 0,
                "price": None,
                "status": "pending",
                "source_type": "category_config",
                "match_rule_id": None,
                "match_reason": "category_config",
                "metadata": {"detailIds": [1044, 1045]},
                "created_by": None,
                "updated_by": None,
            }
        ]
        created = SimpleNamespace(**payloads[0], id=501)

        with (
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details",
                AsyncMock(return_value=details),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads",
                AsyncMock(return_value=payloads),
            ) as build_payloads,
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate",
                AsyncMock(return_value=created),
            ),
            patch.object(PurchaseDecisionService, "_apply_receive_site_priority", AsyncMock(side_effect=lambda db, group, rows: rows)),
            patch.object(PurchaseDecisionService, "_apply_supplier_price_priority", AsyncMock(side_effect=lambda db, group, details, rows: rows)),
            patch.object(PurchaseDecisionService, "_apply_supplier_category_config_priority", AsyncMock(side_effect=lambda db, group, rows: rows)),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(SimpleNamespace(), 98, group)

        build_payloads.assert_awaited_once()
        self.assertEqual([item.partner_id for item in result], [920208])

    async def test_existing_group_candidates_are_ranked_for_decision_display(self):
        group = SimpleNamespace(id=98, request_id=78, group_uid='MS-78-98', biz_type='steel_plate', category_name='parts')
        details = [SimpleNamespace(request_detail_id=1044)]
        existing = [
            SimpleNamespace(
                id=1,
                request_id=78,
                split_group_id=98,
                group_uid='MS-78-98',
                biz_type='steel_plate',
                category_name='parts',
                partner_id=1,
                partner_name='later',
                rank_no=1,
                match_score=0,
                price_score=0,
                delivery_score=0,
                quality_score=0,
                cooperation_score=0,
                total_score=0,
                price=300,
                status='pending',
                source_type='category_config',
                match_rule_id=None,
                match_reason='category_config',
                site_priority_level=2,
                site_priority_type=None,
                ranking_reason='existing_rank',
                metadata_json={},
            ),
            SimpleNamespace(
                id=2,
                request_id=78,
                split_group_id=98,
                group_uid='MS-78-98',
                biz_type='steel_plate',
                category_name='parts',
                partner_id=2,
                partner_name='first',
                rank_no=2,
                match_score=0,
                price_score=0,
                delivery_score=0,
                quality_score=0,
                cooperation_score=0,
                total_score=0,
                price=100,
                status='pending',
                source_type='category_config',
                match_rule_id=None,
                match_reason='category_config',
                site_priority_level=1,
                site_priority_type=None,
                ranking_reason='existing_rank',
                metadata_json={},
            ),
        ]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=existing),
            ),
            patch.object(PurchaseDecisionService, '_apply_receive_site_priority', AsyncMock(side_effect=lambda db, group, rows: rows)),
            patch.object(
                PurchaseDecisionService,
                '_apply_supplier_price_priority',
                AsyncMock(
                    side_effect=lambda db, group, details, rows: (
                        PurchaseDecisionService._apply_price_priority_numbers(rows) or rows
                    )
                ),
            ),
            patch.object(PurchaseDecisionService, '_apply_supplier_category_config_priority', AsyncMock(side_effect=lambda db, group, rows: sorted(rows, key=lambda item: item['site_priority_level']))),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(
                SimpleNamespace(),
                98,
                group,
                details,
            )

        self.assertEqual([item.partner_id for item in result], [2, 1])
        models = PurchaseDecisionService._build_group_candidate_models(result, group)
        self.assertEqual(models[0].price_priority_no, 1)
        self.assertEqual(models[1].price_priority_no, 2)

    async def test_existing_group_candidates_skip_missing_partner_for_decision_display(self):
        group = SimpleNamespace(id=98, request_id=78, group_uid='MS-78-98', biz_type='steel_plate', category_name='parts')
        details = [SimpleNamespace(request_detail_id=1044)]
        existing = [
            SimpleNamespace(
                id=1,
                request_id=78,
                split_group_id=98,
                group_uid='MS-78-98',
                biz_type='steel_plate',
                category_name='parts',
                partner_id=999999,
                partner_name='deleted supplier',
                rank_no=1,
                match_score=0,
                price_score=0,
                delivery_score=0,
                quality_score=0,
                cooperation_score=0,
                total_score=0,
                price=None,
                status='pending',
                source_type='category_config',
                match_rule_id=None,
                match_reason='category_config',
                site_priority_level=None,
                site_priority_type=None,
                ranking_reason='existing_rank',
                metadata_json={},
            ),
            SimpleNamespace(
                id=2,
                request_id=78,
                split_group_id=98,
                group_uid='MS-78-98',
                biz_type='steel_plate',
                category_name='parts',
                partner_id=2,
                partner_name='valid supplier',
                rank_no=2,
                match_score=0,
                price_score=0,
                delivery_score=0,
                quality_score=0,
                cooperation_score=0,
                total_score=0,
                price=None,
                status='pending',
                source_type='category_config',
                match_rule_id=None,
                match_reason='category_config',
                site_priority_level=None,
                site_priority_type=None,
                ranking_reason='existing_rank',
                metadata_json={},
            ),
        ]
        db = SimpleNamespace(execute=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=existing),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PartnerDao.list_partners_by_ids',
                AsyncMock(return_value=[SimpleNamespace(id=2)]),
            ),
            patch.object(PurchaseDecisionService, '_apply_receive_site_priority', AsyncMock(side_effect=lambda db, group, rows: rows)),
            patch.object(PurchaseDecisionService, '_apply_supplier_price_priority', AsyncMock(side_effect=lambda db, group, details, rows: rows)),
            patch.object(PurchaseDecisionService, '_apply_supplier_category_config_priority', AsyncMock(side_effect=lambda db, group, rows: rows)),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(
                db,
                98,
                group,
                details,
            )

        self.assertEqual([item.partner_id for item in result], [2])

    def test_build_status_label_uses_phase1_registry_labels(self):
        group = SimpleNamespace(group_status='reconfirm_required')

        result = PurchaseDecisionService._build_status_label(group)

        self.assertEqual(result, '待重新确认')

    async def test_confirm_group_decision_marks_group_confirmed(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=1,
            group_no='PG20260429001',
            supplier_id=9,
            supplier_name='供应商A',
            group_status='pending_delivery_confirm',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=1,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='按组总价',
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_id, 1)
        self.assertEqual(result.group_status, 'decision_confirmed')
        update_group.assert_awaited_once()

    async def test_confirm_group_decision_rejects_already_confirmed_group(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=34,
            group_no='PG20260513034',
            supplier_id=9,
            supplier_name='Supplier A',
            group_status='decision_confirmed',
            abnormal_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            with self.assertRaisesRegex(ValueError, '已完成'):
                await PurchaseDecisionService.confirm_group_decision_services(
                    db,
                    group_id=34,
                    payload=PurchaseDecisionConfirmModel(
                        deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                        pricingMode='fixed_total',
                        finalConfirmedPrice=1234.5,
                    ),
                    operator_id=1,
                    operator_name='tester',
                )

        update_group.assert_not_awaited()
        db.commit.assert_not_awaited()

    async def test_submit_hardware_quote_for_approval_creates_pending_price_approvals(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=41,
            group_no='PG20260513041',
            request_id=71,
            request_no='PR202605130041',
            biz_type='hardware_standard',
            group_status='pending_pricing_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=7101,
            material_no='GP-20-120',
            material_name='Guide Pin',
            specification='20x120',
        )
        supplier = SimpleNamespace(id=920208, partner_code='S920208', partner_name='Hardware Supplier')
        created_price = SimpleNamespace(
            id=9001,
            material_no='GP-20-120',
            material_name='Guide Pin',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            unit_price=12.5,
        )
        created_approval = SimpleNamespace(id=8001)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.get_supplier_by_id',
                AsyncMock(return_value=supplier),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_hardware_price',
                AsyncMock(return_value=created_price),
            ) as add_hardware_price,
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_price_approval',
                AsyncMock(return_value=created_approval),
            ) as add_price_approval,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_hardware_quote_service.PurchaseDecisionHardwareQuoteService._pending_quote_approval_ids',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.submit_hardware_quote_for_approval_services(
                db,
                group_id=41,
                payload=PurchaseDecisionHardwareQuoteSubmitModel(
                    supplierId=920208,
                    remark='五金询价报价',
                    lines=[{'requestDetailId': 7101, 'unitPrice': 12.5}],
                ),
                operator_id=7,
            )

        self.assertEqual(result.approval_count, 1)
        self.assertEqual(result.approval_ids, [8001])
        price_model = add_hardware_price.await_args.args[1]
        self.assertEqual(price_model.approval_status, 'pending')
        self.assertEqual(price_model.source_type, 'split_group_quote')
        self.assertEqual(price_model.source_ref, 'split_group:41:detail:7101')
        approval_model = add_price_approval.await_args.args[1]
        self.assertEqual(approval_model.price_type, 'hardware')
        self.assertEqual(approval_model.status, 'pending')
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['group_status'], 'pending_pricing_confirm')
        self.assertEqual(update_dict['pricing_mode'], 'hardware_quote')
        db.commit.assert_awaited_once()

    async def test_submit_hardware_quote_for_approval_allows_decision_confirmed_without_order(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=42,
            group_no='PG20260513042',
            request_id=72,
            request_no='PR202605130042',
            biz_type='hardware_standard',
            group_status='decision_confirmed',
            order_id=None,
            order_no=None,
        )
        detail = SimpleNamespace(
            request_detail_id=7201,
            material_no='GP-20-121',
            material_name='Guide Pin',
            specification='20x121',
        )
        supplier = SimpleNamespace(id=920208, partner_code='S920208', partner_name='Hardware Supplier')
        created_price = SimpleNamespace(
            id=9002,
            material_no='GP-20-121',
            material_name='Guide Pin',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            unit_price=13.5,
        )
        created_approval = SimpleNamespace(id=8002)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.get_supplier_by_id',
                AsyncMock(return_value=supplier),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_hardware_price',
                AsyncMock(return_value=created_price),
            ) as add_hardware_price,
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_price_approval',
                AsyncMock(return_value=created_approval),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_hardware_quote_service.PurchaseDecisionHardwareQuoteService._pending_quote_approval_ids',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.submit_hardware_quote_for_approval_services(
                db,
                group_id=42,
                payload=PurchaseDecisionHardwareQuoteSubmitModel(
                    supplierId=920208,
                    remark='quote approval after failed order',
                    lines=[{'requestDetailId': 7201, 'unitPrice': 13.5}],
                ),
                operator_id=7,
            )

        self.assertEqual(result.approval_ids, [8002])
        add_hardware_price.assert_awaited_once()
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['group_status'], 'pending_pricing_confirm')
        self.assertEqual(update_dict['pricing_mode'], 'hardware_quote')
        db.commit.assert_awaited_once()

    async def test_submit_hardware_quote_for_approval_reuses_existing_pending_approval(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=43,
            group_no='PG20260513043',
            request_id=73,
            request_no='PR202605130043',
            biz_type='hardware_standard',
            group_status='pending_pricing_confirm',
            order_id=None,
            order_no=None,
        )
        detail = SimpleNamespace(
            request_detail_id=7301,
            material_no='GP-20-122',
            material_name='Guide Pin',
            specification='20x122',
        )
        supplier = SimpleNamespace(id=920208, partner_code='S920208', partner_name='Hardware Supplier')

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.get_supplier_by_id',
                AsyncMock(return_value=supplier),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_hardware_price',
                AsyncMock(),
            ) as add_hardware_price,
            patch(
                'module_admin.service.purchase_decision_service.ProcurePriceDao.add_price_approval',
                AsyncMock(),
            ) as add_price_approval,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_hardware_quote_service.PurchaseDecisionHardwareQuoteService._pending_quote_approval_ids',
                AsyncMock(return_value=[8003]),
            ),
        ):
            result = await PurchaseDecisionService.submit_hardware_quote_for_approval_services(
                db,
                group_id=43,
                payload=PurchaseDecisionHardwareQuoteSubmitModel(
                    supplierId=920208,
                    remark='repeat click should be idempotent',
                    lines=[{'requestDetailId': 7301, 'unitPrice': 14.5}],
                ),
                operator_id=7,
            )

        self.assertEqual(result.approval_ids, [8003])
        add_hardware_price.assert_not_awaited()
        add_price_approval.assert_not_awaited()
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['group_status'], 'pending_pricing_confirm')
        db.commit.assert_awaited_once()

    async def test_confirm_group_decision_selects_group_candidate_supplier(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=35,
            group_no='PG20260513001',
            supplier_id=None,
            supplier_name=None,
            group_status='pending_supplier_confirm',
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=False,
        )
        candidate = SimpleNamespace(
            id=101,
            partner_id=920205,
            partner_name='青岛腾鸿杰金属材料有限公司',
            rank_no=1,
            total_score=96,
            status='pending',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[candidate]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ) as update_detail_snapshot,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ) as mark_candidate_selected,
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=35,
                payload=PurchaseDecisionConfirmModel(
                    supplierId=920205,
                    deliveryDate=datetime(2026, 5, 20, 10, 0, 0),
                    pricingMode='weight_based',
                    finalConfirmedPrice=3210.0,
                    pricingRemark='按重量价确认',
                ),
                operator_id=7,
                operator_name='采购员A',
            )

        self.assertEqual(result.group_id, 35)
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['supplier_id'], 920205)
        self.assertEqual(update_dict['supplier_name'], '青岛腾鸿杰金属材料有限公司')
        update_detail_snapshot.assert_awaited_once_with(
            db,
            group_id=35,
            supplier_id=920205,
            supplier_name='青岛腾鸿杰金属材料有限公司',
        )
        mark_candidate_selected.assert_awaited_once_with(db, 35, 920205)
        db.commit.assert_awaited_once()

    async def test_confirm_group_decision_syncs_request_detail_supplier_confirmation(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=39,
            group_no='PG20260513039',
            supplier_id=920205,
            supplier_name='青岛腾鸿杰金属材料有限公司',
            group_status='pending_delivery_confirm',
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=False,
        )
        group_details = [
            SimpleNamespace(request_detail_id=846),
            SimpleNamespace(request_detail_id=847),
        ]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=group_details),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.edit_purchase_request_detail_dao',
                AsyncMock(),
            ) as edit_detail,
        ):
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=39,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 20, 10, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='group confirm sync',
                ),
                operator_id=7,
                operator_name='tester',
            )

        self.assertEqual(edit_detail.await_count, 2)
        first_payload = edit_detail.await_args_list[0].args[1]
        second_payload = edit_detail.await_args_list[1].args[1]
        self.assertEqual(first_payload['id'], 846)
        self.assertEqual(second_payload['id'], 847)
        self.assertEqual(first_payload['supplier_id'], 920205)
        self.assertEqual(first_payload['supplier_name'], '青岛腾鸿杰金属材料有限公司')
        self.assertEqual(first_payload['supplier_confirmed_flag'], 1)
        self.assertEqual(first_payload['updated_by'], 7)
        self.assertIsNotNone(first_payload['updated_at'])

    async def test_confirm_group_decision_rejects_supplier_outside_group_candidates(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=36,
            group_no='PG20260513002',
            supplier_id=None,
            supplier_name=None,
            group_status='pending_supplier_confirm',
        )
        candidate = SimpleNamespace(partner_id=920205, partner_name='青岛腾鸿杰金属材料有限公司')

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[candidate]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            with self.assertRaisesRegex(ValueError, '候选供应商'):
                await PurchaseDecisionService.confirm_group_decision_services(
                    db,
                    group_id=36,
                    payload=PurchaseDecisionConfirmModel(
                        supplierId=920999,
                        deliveryDate=datetime(2026, 5, 20, 10, 0, 0),
                        pricingMode='weight_based',
                        finalConfirmedPrice=3210.0,
                    ),
                    operator_id=7,
                    operator_name='采购员A',
                )

        update_group.assert_not_awaited()
        db.commit.assert_not_awaited()

    async def test_get_group_detail_includes_group_supplier_candidates(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=5,
            group_no='PG20260511001',
            request_id=100,
            request_no='PR100',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M-100',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=2,
            total_amount=0,
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=501,
            material_no='GL-01',
            material_name='模架板',
            specification='20x30',
            part_name=None,
            group_quantity=2,
        )
        candidate = SimpleNamespace(
            id=9,
            partner_id=88,
            partner_name='供应商A',
            rank_no=1,
            total_score=95,
            status='pending',
            match_reason='命中规则#31',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[candidate]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 5)

        self.assertEqual(result.group_id, 5)
        self.assertEqual(len(result.details), 1)
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].partner_name, '供应商A')
        self.assertEqual(result.candidates[0].match_reason, '命中规则#31')

    async def test_hardware_price_group_candidates_come_from_matched_price_rows(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=5,
            request_id=23,
            group_uid='PG-5',
            biz_type='hardware_standard',
            category_name='五金',
            pricing_mode='detail_sum',
            supplier_id=920214,
            group_status='decision_confirmed',
        )
        details = [
            SimpleNamespace(
                request_detail_id=301,
                material_no='SGPH 25-140',
                material_name='内导柱',
                specification='SGPH 25-140/-',
                group_quantity=8,
            )
        ]
        stale_candidates = [
            SimpleNamespace(partner_id=1, partner_name='青岛致达精密机械有限公司', metadata_json={}),
            SimpleNamespace(partner_id=2, partner_name='米思米（中国）精密机械贸易有限公司', metadata_json={}),
            SimpleNamespace(partner_id=3, partner_name='东莞市金捷精密模具配件有限公司', metadata_json={}),
        ]
        hardware_price = SimpleNamespace(
            id=11,
            material_no='SGPH 25-140',
            material_name='内导柱',
            specification='SGPH 25-140/-',
            brand=None,
            unit_price=6,
            supplier_id=920214,
            supplier_name='青岛鹏信五金制品有限公司',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=stale_candidates),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_hardware_price_rows',
                AsyncMock(return_value=[hardware_price]),
            ),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(db, 5, group, details)

        self.assertEqual([item.partner_id for item in result], [920214])
        self.assertEqual(result[0].partner_name, '青岛鹏信五金制品有限公司')
        self.assertEqual(result[0].price, 48)
        self.assertEqual(result[0].rank_no, 1)
        self.assertEqual(result[0].status, 'selected')

    async def test_hardware_price_candidates_sort_by_price_supplier_then_receive_priority(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=6,
            request_id=24,
            group_uid='PG-6',
            biz_type='hardware_standard',
            category_name='五金',
            pricing_mode='detail_sum',
            supplier_id=None,
            receive_site_id=88,
            group_status='pending_supplier_confirm',
        )
        details = [
            SimpleNamespace(
                request_detail_id=302,
                material_no='SGPH 25-140',
                material_name='内导柱',
                specification='SGPH 25-140/-',
                group_quantity=1,
            )
        ]
        hardware_prices = [
            SimpleNamespace(
                material_no='SGPH 25-140',
                material_name='内导柱',
                specification='SGPH 25-140/-',
                brand=None,
                unit_price=10,
                supplier_id=1,
                supplier_name='收货优先供应商',
            ),
            SimpleNamespace(
                material_no='SGPH 25-140',
                material_name='内导柱',
                specification='SGPH 25-140/-',
                brand=None,
                unit_price=8,
                supplier_id=2,
                supplier_name='供应商优先供应商',
            ),
            SimpleNamespace(
                material_no='SGPH 25-140',
                material_name='内导柱',
                specification='SGPH 25-140/-',
                brand=None,
                unit_price=8,
                supplier_id=3,
                supplier_name='同价收货优先供应商',
            ),
        ]
        site_priorities = [
            SimpleNamespace(supplier_id=1, receive_site_id=88, priority_level=1, priority_type='preferred'),
            SimpleNamespace(supplier_id=2, receive_site_id=88, priority_level=2, priority_type='backup'),
            SimpleNamespace(supplier_id=3, receive_site_id=88, priority_level=1, priority_type='preferred'),
        ]
        category_configs = [
            SimpleNamespace(supplier_id=2, enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=3, enabled=1, priority_no=2),
            SimpleNamespace(supplier_id=1, enabled=1, priority_no=3),
        ]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_hardware_price_rows',
                AsyncMock(return_value=hardware_prices),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierReceiveSitePriorityDao.list_by_receive_site_and_suppliers',
                AsyncMock(return_value=site_priorities),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ReceiveSiteDao.get_by_id',
                AsyncMock(return_value=SimpleNamespace(id=88)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PartnerDao.list_partners_by_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=category_configs),
            ),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(db, 6, group, details)

        self.assertEqual([item.partner_id for item in result], [2, 3, 1])
        self.assertEqual([item.rank_no for item in result], [1, 2, 3])
        self.assertEqual([item.price_priority_no for item in result], [1, 2, 3])
        self.assertEqual([item.supplier_priority_no for item in result], [1, 2, 3])
        self.assertEqual([item.site_priority_level for item in result], [2, 1, 1])

    async def test_get_group_detail_exposes_biz_type_for_steel_pricing_defaults(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=55,
            group_no='PG20260514001',
            request_id=155,
            request_no='PR155',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M-155',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=2,
            total_amount=880.5,
            group_status='pending_supplier_confirm',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 55)

        self.assertEqual(result.biz_type, 'steel_plate')
        self.assertEqual(result.total_amount, 880.5)

    async def test_get_group_detail_falls_back_to_request_expected_date_when_group_delivery_date_missing(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=57,
            group_no='PG20260519001',
            request_id=71,
            request_no='PR20260515082414',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M-157',
            receive_mode='company_warehouse',
            detail_count=0,
            total_quantity=0,
            total_amount=0,
            delivery_date=None,
            group_status='pending_supplier_confirm',
        )
        request = SimpleNamespace(
            id=71,
            expected_date=datetime(2026, 5, 18, 0, 0, 0),
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=request),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 57)

        self.assertEqual(result.delivery_date, datetime(2026, 5, 18, 0, 0, 0))

    async def test_list_group_rows_falls_back_to_request_expected_date_when_group_delivery_date_missing(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=58,
            group_no='PG20260517004',
            request_id=72,
            request_no='PR20260515082106',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M-158',
            receive_mode='company_warehouse',
            detail_count=0,
            total_quantity=0,
            total_amount=0,
            delivery_date=None,
            group_status='pending_supplier_confirm',
        )
        request = SimpleNamespace(
            id=72,
            expected_date=datetime(2026, 5, 18, 0, 0, 0),
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_rows',
                AsyncMock(return_value=[group]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=request),
            ),
        ):
            result = await PurchaseDecisionService.list_group_rows_services(db)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].delivery_date, datetime(2026, 5, 18, 0, 0, 0))

    async def test_get_group_detail_recalculates_steel_amount_in_decision_stage(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=56,
            group_no='PG20260514002',
            request_id=156,
            request_no='PR156',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='零件',
            mold_no='M-156',
            receive_mode=None,
            detail_count=1,
            total_quantity=4,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=5601,
            material_no='U1-01',
            material_name='上垫板',
            specification='50L*150W*85.8T',
            material_mark='45#',
            part_name=None,
            group_quantity=4,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5601,
            material_mark='45#',
            length=50,
            quantity=4,
            weight=20.21,
            unit_price=None,
            total_price=None,
        )
        steel_price = SimpleNamespace(id=1, supplier_id=920216, unit_price=5.9)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[steel_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 56)

        self.assertEqual(result.receive_mode, None)
        self.assertEqual(result.total_amount, 119.24)
        self.assertEqual(result.suggested_price, 119.24)
        self.assertEqual(result.details[0].unit_price, 5.9)
        self.assertEqual(result.details[0].total_price, 119.24)

    async def test_get_group_detail_recalculates_prices_for_preview_supplier(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=58,
            group_no='PG20260514004',
            request_id=158,
            request_no='PR158',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='parts',
            mold_no='M-158',
            receive_mode=None,
            detail_count=1,
            total_quantity=4,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=5801,
            material_no='U1-03',
            material_name='Upper Plate',
            specification='50L*150W*85.8T',
            material_mark='45#',
            part_name=None,
            group_quantity=4,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5801,
            material_mark='45#',
            length=50,
            quantity=4,
            weight=20.21,
            unit_price=None,
            total_price=None,
        )
        supplier_a_price = SimpleNamespace(id=1, supplier_id=920216, unit_price=5.9)
        supplier_b_price = SimpleNamespace(id=2, supplier_id=920208, unit_price=6.5)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[supplier_a_price, supplier_b_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 58, preview_supplier_id=920208)

        self.assertEqual(result.supplier_id, 920208)
        self.assertEqual(result.total_amount, 131.37)
        self.assertEqual(result.suggested_price, 131.37)
        self.assertEqual(result.details[0].unit_price, 6.5)
        self.assertEqual(result.details[0].steel_base_amount, 131.37)
        self.assertEqual(result.details[0].total_price, 131.37)

    async def test_hardware_preview_supplier_ignores_stale_detail_price_snapshot(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=60,
            group_no='PG20260514006',
            request_id=160,
            request_no='PR160',
            supplier_id=None,
            supplier_name=None,
            biz_type='hardware_standard',
            category_name='hardware',
            mold_no='M-160',
            receive_mode=None,
            detail_count=1,
            total_quantity=3,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_pricing_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=6001,
            material_no='SWF 10-50',
            material_name='Yellow Spring',
            specification='SWF 10-50/-',
            material_mark=None,
            part_name=None,
            group_quantity=3,
            unit_price=99,
            total_price=297,
        )
        request_detail = SimpleNamespace(
            id=6001,
            material_no='SWF 10-50',
            material_name='Yellow Spring',
            specification='SWF 10-50/-',
            brand=None,
            quantity=3,
            weight=0,
            unit_price=None,
            total_price=None,
        )
        selected_supplier_price = SimpleNamespace(
            id=1,
            supplier_id=920214,
            supplier_name='Hardware Supplier',
            material_no='SWF 10-50',
            material_name='Yellow Spring',
            specification='SWF 10-50/-',
            brand=None,
            unit_price=2,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_hardware_price_rows',
                AsyncMock(return_value=[selected_supplier_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 60, preview_supplier_id=920214)

        self.assertEqual(result.supplier_id, 920214)
        self.assertEqual(result.details[0].unit_price, 2)
        self.assertEqual(result.details[0].total_price, 6)
        self.assertEqual(result.total_amount, 6)

    async def test_get_group_detail_uses_selected_supplier_quote_prices_after_order(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=25,
            group_no='PG20260626025',
            request_id=55,
            request_no='PR20260626130719',
            supplier_id=920217,
            supplier_name='Supplier A',
            biz_type='hardware_standard',
            category_name='hardware',
            mold_no='M250238-P4',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            delivery_date=datetime(2026, 7, 10, 8, 0, 0),
            pricing_mode='supplier_quote',
            final_confirmed_price=8,
            group_status='ordered',
            order_id=7025,
            order_no='PO20260626025',
        )
        detail = SimpleNamespace(
            request_detail_id=81301,
            material_no='M250238-P4-A01',
            material_name='Top Pin',
            specification='M250238-P4-A01',
            part_name='Top Pin',
            group_quantity=1,
            unit_price=None,
            total_price=0,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch.object(
                PurchaseDecisionService,
                '_resolve_group_pricing',
                AsyncMock(
                    return_value={
                        'detail_rows': [
                            {
                                'request_detail_id': 81301,
                                'material_no': 'M250238-P4-A01',
                                'material_name': 'Top Pin',
                                'specification': 'M250238-P4-A01',
                                'group_quantity': 1,
                                'unit_price': None,
                                'total_price': 0,
                            }
                        ],
                        'group_total_amount': None,
                    }
                ),
            ),
            patch.object(
                PurchaseDecisionOrderService,
                '_load_supplier_quote_for_group',
                AsyncMock(
                    return_value={
                        'finalConfirmedPrice': 8,
                        'linePrices': [{'requestDetailId': 81301, 'quotedPrice': 8}],
                    }
                ),
            ) as load_quote,
            patch.object(
                PurchaseDecisionService,
                '_get_or_rebuild_group_candidates',
                AsyncMock(return_value=[]),
            ),
            patch.object(
                PurchaseDecisionService,
                '_build_candidate_quote_status_map',
                AsyncMock(return_value={}),
            ),
            patch.object(
                PurchaseDecisionService,
                '_load_group_detail_source_map',
                AsyncMock(return_value={}),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 25)

        load_quote.assert_awaited_once()
        self.assertEqual(result.total_amount, 8)
        self.assertEqual(result.details[0].unit_price, 8)
        self.assertEqual(result.details[0].total_price, 8)

    async def test_get_group_detail_exposes_steel_long_fee_breakdown(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=57,
            group_no='PG20260514003',
            request_id=157,
            request_no='PR157',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='零件',
            mold_no='M-157',
            receive_mode=None,
            detail_count=1,
            total_quantity=2,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=5701,
            material_no='U1-02',
            material_name='长条钢件',
            specification='800L*150W*20T',
            material_mark='45#',
            part_name=None,
            group_quantity=2,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5701,
            material_mark='45#',
            length=800,
            quantity=2,
            weight=10,
            unit_price=None,
            total_price=None,
        )
        steel_price = SimpleNamespace(id=11, supplier_id=920216, unit_price=5.9)
        long_fee_rule = SimpleNamespace(id=31, length_start=700, length_end=900, fee_price=0.35)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[steel_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[long_fee_rule]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 57)

        self.assertEqual(result.details[0].steel_base_unit_price, 5.9)
        self.assertEqual(result.details[0].steel_long_fee_rule_id, 31)
        self.assertEqual(result.details[0].steel_long_fee_price, 0.35)
        self.assertEqual(result.details[0].split_weight, 10)
        self.assertEqual(result.details[0].steel_base_amount, 59.0)
        self.assertEqual(result.details[0].steel_long_fee_amount, 0.7)
        self.assertEqual(result.details[0].unit_price, 5.9)
        self.assertEqual(result.details[0].total_price, 59.7)

    async def test_preview_supplier_uses_selected_supplier_long_fee_when_price_row_is_shared(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(
            id=59,
            group_no='PG20260514005',
            request_id=159,
            request_no='PR159',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='parts',
            mold_no='M-159',
            receive_mode=None,
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=5901,
            material_no='U1-01',
            material_name='Upper Plate',
            specification='1400L*1450W*40T',
            material_mark='45#',
            part_name=None,
            group_quantity=1,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5901,
            material_mark='45#',
            specification='1400L*1450W*40T',
            length=1400,
            quantity=1,
            weight=637.42,
            unit_price=None,
            total_price=None,
        )
        shared_price = SimpleNamespace(id=25, supplier_id=920205, supplier_ids=[920208], unit_price=5.9)
        long_fee_rule = SimpleNamespace(id=6, supplier_id=920208, length_start=800, length_end=5000, fee_price=160)

        async def load_long_fee_rules(_db, *, supplier_id, material_mark):
            if supplier_id == 920208 and material_mark == '45#':
                return [long_fee_rule]
            return []

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[shared_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(side_effect=load_long_fee_rules),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 59, preview_supplier_id=920208)

        self.assertEqual(result.total_amount, 3920.78)
        self.assertEqual(result.suggested_price, 3920.78)
        self.assertEqual(result.details[0].steel_base_amount, 3760.78)
        self.assertEqual(result.details[0].steel_long_fee_rule_id, 6)
        self.assertEqual(result.details[0].steel_long_fee_price, 160)
        self.assertEqual(result.details[0].steel_long_fee_amount, 160)
        self.assertEqual(result.details[0].total_price, 3920.78)

    async def test_get_group_detail_normalizes_legacy_match_reason_text(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=8,
            group_no='PG20260511008',
            request_id=108,
            request_no='PR108',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M-108',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=801,
            material_no='GL-08',
            material_name='上托板',
            specification='20x30',
            part_name=None,
            group_quantity=1,
        )
        candidate = SimpleNamespace(
            id=18,
            partner_id=99,
            partner_name='supplier-a',
            rank_no=1,
            total_score=95,
            status='pending',
            match_reason='命中供应商匹配规则；物料分类匹配；关键词命中:托板',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[candidate]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 8)

        self.assertEqual(result.candidates[0].match_reason, '分类=钢料，关键词=托板')

    async def test_get_group_detail_rebuilds_missing_group_supplier_candidates(self):
        db = SimpleNamespace(commit=AsyncMock())
        group = SimpleNamespace(
            id=37,
            group_no='PG20260513001',
            request_id=66,
            request_no='PR20260513100956',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='零件',
            mold_no='M260013-P3',
            receive_mode='company_warehouse',
            detail_count=2,
            total_quantity=73,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        details = [
            SimpleNamespace(
                request_detail_id=584,
                material_no='U1-01',
                material_name='上托板',
                specification='1400L*1450W*40T',
                part_name=None,
                group_quantity=1,
            ),
            SimpleNamespace(
                request_detail_id=590,
                material_no='UB-01',
                material_name='上垫板',
                specification='50L*150W*85.8T',
                part_name=None,
                group_quantity=4,
            ),
        ]
        detail_candidates = [
            SimpleNamespace(
                partner_id=920216,
                partner_name='昆山楚汇特钢材有限公司',
                rank_no=1,
                match_score=70,
                price_score=10,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=102,
                source_type='match_rule',
                match_reason='命中规则#19',
            ),
            SimpleNamespace(
                partner_id=920209,
                partner_name='青岛宏兴泰精密机械有限公司',
                rank_no=2,
                match_score=68,
                price_score=9,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=99,
                source_type='match_rule',
                match_reason='命中规则#16',
            ),
        ]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ) as delete_group_candidates,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ) as add_group_candidate,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=self._group_candidate_payloads_from_candidates(
                    request_id=66,
                    split_group_id=37,
                    group_uid='MS-66-37',
                    biz_type='steel_plate',
                    category_name='零件',
                    candidates=detail_candidates,
                    detail_ids=[584, 590],
                )),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 37)

        delete_group_candidates.assert_awaited_once_with(db, 37)
        self.assertEqual(add_group_candidate.await_count, 2)
        db.commit.assert_not_awaited()
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[0].partner_name, '昆山楚汇特钢材有限公司')

    async def test_get_group_detail_rebuild_applies_supplier_category_config_priority(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=40,
            group_no='PG20260513040',
            request_id=66,
            request_no='PR20260513100956',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='闆朵欢',
            mold_no='M260013-P3',
            receive_mode='company_warehouse',
            detail_count=2,
            total_quantity=73,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        details = [
            SimpleNamespace(request_detail_id=584, material_no='U1-01', material_name='part-a', specification='100*100*20', part_name=None, group_quantity=1),
            SimpleNamespace(request_detail_id=590, material_no='UB-01', material_name='part-b', specification='50*150*85.8T', part_name=None, group_quantity=4),
        ]
        detail_candidates = [
            SimpleNamespace(
                partner_id=920216,
                partner_name='supplier-a',
                rank_no=1,
                match_score=70,
                price_score=10,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=102,
                source_type='match_rule',
                match_reason='rule-a',
            ),
            SimpleNamespace(
                partner_id=920209,
                partner_name='supplier-b',
                rank_no=2,
                match_score=68,
                price_score=9,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=99,
                source_type='match_rule',
                match_reason='rule-b',
            ),
        ]
        config_rows = [
            SimpleNamespace(supplier_id=920216, enabled=1, priority_no=2),
            SimpleNamespace(supplier_id=920209, enabled=1, priority_no=1),
        ]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ) as add_group_candidate,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=self._group_candidate_payloads_from_candidates(
                    request_id=66,
                    split_group_id=40,
                    group_uid='MS-66-40',
                    biz_type='steel_plate',
                    category_name='零件',
                    candidates=detail_candidates,
                    detail_ids=[584, 590],
                )),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=config_rows),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 40)

        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[0].partner_id, 920209)
        self.assertEqual(result.candidates[1].partner_id, 920216)
        first_payload = add_group_candidate.await_args_list[0].args[1]
        self.assertNotIn('config_priority_no', first_payload)
        self.assertNotIn('config_rank_order', first_payload)

    async def test_supplier_category_config_keeps_receive_site_priority_before_config_priority(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(biz_type='steel_plate', category_name='parts')
        payloads = [
            {
                'partner_id': 1,
                'partner_name': 'site-priority-supplier',
                'site_priority_level': 1,
                'rank_no': 1,
                'total_score': 90,
                'price': 100,
            },
            {
                'partner_id': 2,
                'partner_name': 'config-priority-supplier',
                'site_priority_level': 2,
                'rank_no': 2,
                'total_score': 95,
                'price': 10,
            },
        ]
        config_rows = [
            SimpleNamespace(supplier_id=2, enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=1, enabled=1, priority_no=2),
        ]

        with patch(
            'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
            AsyncMock(return_value=config_rows),
        ):
            result = await PurchaseDecisionService._apply_supplier_category_config_priority(db, group, payloads)

        self.assertEqual([item['partner_id'] for item in result], [1, 2])
        self.assertEqual(result[0]['supplier_priority_no'], 2)
        self.assertEqual(result[1]['supplier_priority_no'], 1)

    async def test_supplier_category_config_resolves_user_id_before_filtering_candidates(self):
        user_rows = [SimpleNamespace(user_id=920208, partner_id=208, partner_name='Kebo user')]
        db = SimpleNamespace(execute=AsyncMock(return_value=_FakeDbResult(user_rows)))
        group = SimpleNamespace(biz_type='steel_plate', category_name='parts')
        payloads = [
            {
                'partner_id': 208,
                'partner_name': 'Kebo partner',
                'site_priority_level': None,
                'rank_no': 1,
                'total_score': 0,
                'price': 100,
            },
            {
                'partner_id': 209,
                'partner_name': 'Other partner',
                'site_priority_level': None,
                'rank_no': 2,
                'total_score': 0,
                'price': 50,
            },
        ]
        config_rows = [
            SimpleNamespace(supplier_id=920208, enabled=1, priority_no=1),
        ]
        partner = SimpleNamespace(id=208, partner_name='Kebo partner')

        with (
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=config_rows),
            ),
            patch(
                'module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids',
                AsyncMock(side_effect=[[], [partner]]),
            ),
        ):
            result = await PurchaseDecisionService._apply_supplier_category_config_priority(db, group, payloads)

        self.assertEqual([item['partner_id'] for item in result], [208])
        self.assertEqual(result[0]['supplier_priority_no'], 1)

    async def test_candidate_priority_scores_use_receive_config_and_price_priority(self):
        db = SimpleNamespace(execute=AsyncMock())
        group = SimpleNamespace(biz_type='steel_plate', category_name='parts')
        payloads = [
            {
                'partner_id': 1,
                'partner_name': 'receive-first',
                'site_priority_level': 1,
                'rank_no': 1,
                'total_score': 0,
                'price': 300,
            },
            {
                'partner_id': 2,
                'partner_name': 'supplier-first',
                'site_priority_level': 2,
                'rank_no': 2,
                'total_score': 0,
                'price': 100,
            },
        ]
        config_rows = [
            SimpleNamespace(supplier_id=2, enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=1, enabled=1, priority_no=2),
        ]

        with patch(
            'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
            AsyncMock(return_value=config_rows),
        ):
            result = await PurchaseDecisionService._apply_supplier_category_config_priority(db, group, payloads)

        self.assertEqual([item['partner_id'] for item in result], [1, 2])
        self.assertEqual([item['price_priority_no'] for item in result], [2, 1])
        self.assertGreater(result[0]['total_score'], 0)
        self.assertGreater(result[1]['total_score'], 0)

    async def test_existing_candidate_user_id_is_normalized_to_bound_partner_id(self):
        user_rows = [SimpleNamespace(user_id=920208, partner_id=208, partner_name='Kebo user')]
        db = SimpleNamespace(execute=AsyncMock(return_value=_FakeDbResult(user_rows)))
        payloads = [
            {'partner_id': 920208, 'partner_name': 'Kebo user', 'rank_no': 1},
            {'partner_id': 999999, 'partner_name': 'deleted supplier', 'rank_no': 2},
        ]
        partner = SimpleNamespace(id=208, partner_name='Kebo partner')

        with patch(
            'module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids',
            AsyncMock(side_effect=[[], [partner]]),
        ):
            result = await PurchaseDecisionService._normalize_candidate_payload_partner_refs(db, payloads)

        self.assertEqual([item['partner_id'] for item in result], [208])
        self.assertEqual(result[0]['partner_name'], 'Kebo partner')

    def test_candidate_model_exposes_priority_fields_from_metadata(self):
        candidates = [
            SimpleNamespace(
                id=1,
                partner_id=920208,
                partner_name='supplier-a',
                rank_no=1,
                match_score=0,
                price_score=0,
                delivery_score=0,
                quality_score=0,
                cooperation_score=0,
                total_score=287,
                price=300,
                status='pending',
                source_type='category_config',
                match_reason='category_config',
                site_priority_level=1,
                site_priority_type='preferred',
                ranking_reason='receive_site_priority',
                metadata_json={'supplierPriorityNo': 2, 'pricePriorityNo': 3},
            )
        ]

        result = PurchaseDecisionService._build_group_candidate_models(
            candidates,
            SimpleNamespace(biz_type='steel_plate'),
        )

        self.assertEqual(result[0].supplier_priority_no, 2)
        self.assertEqual(result[0].price_priority_no, 3)

    async def test_get_group_detail_rebuild_uses_supplier_steel_price_as_ranking_reference(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=41,
            group_no='PG20260513041',
            request_id=67,
            request_no='PR20260513100957',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='零件',
            mold_no='M260013-P4',
            receive_mode='company_warehouse',
            receive_site_id=None,
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            delivery_date=datetime(2026, 5, 18, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        details = [
            SimpleNamespace(
                request_detail_id=591,
                material_no='UB-02',
                material_name='part-c',
                specification='50*150*85.8T',
                material_mark='45#',
                part_name=None,
                group_quantity=1,
            ),
        ]
        request_detail = SimpleNamespace(
            id=591,
            material_mark='45#',
            length=50,
            quantity=1,
            weight=10,
        )
        detail_candidates = [
            SimpleNamespace(
                partner_id=920216,
                partner_name='expensive-supplier',
                rank_no=1,
                match_score=70,
                price_score=10,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=102,
                source_type='match_rule',
                match_reason='rule-a',
            ),
            SimpleNamespace(
                partner_id=920209,
                partner_name='cheap-supplier',
                rank_no=2,
                match_score=68,
                price_score=9,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=99,
                source_type='match_rule',
                match_reason='rule-b',
            ),
        ]
        expensive_price = SimpleNamespace(id=1, supplier_id=920216, unit_price=8.0)
        cheap_price = SimpleNamespace(id=2, supplier_id=920209, unit_price=5.0)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ) as add_group_candidate,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[
                    self._group_candidate_payload(
                        request_id=66,
                        split_group_id=37,
                        group_uid='MS-66-37',
                        biz_type='steel_plate',
                        category_name='零件',
                        partner_id=920216,
                        partner_name=getattr(detail_candidates[0], 'partner_name'),
                        rank_no=1,
                        total_score=102,
                        match_reason=getattr(detail_candidates[0], 'match_reason'),
                        detail_ids=[584, 590],
                    ),
                    self._group_candidate_payload(
                        request_id=66,
                        split_group_id=37,
                        group_uid='MS-66-37',
                        biz_type='steel_plate',
                        category_name='零件',
                        partner_id=920209,
                        partner_name=getattr(detail_candidates[1], 'partner_name'),
                        rank_no=2,
                        total_score=99,
                        match_reason=getattr(detail_candidates[1], 'match_reason'),
                        detail_ids=[584, 590],
                    ),
                ]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[expensive_price, cheap_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 41)

        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[0].partner_id, 920209)
        self.assertEqual(result.candidates[0].price, 50.0)
        self.assertEqual(result.candidates[1].partner_id, 920216)
        self.assertEqual(result.candidates[1].price, 80.0)

    async def test_get_group_detail_rebuild_uses_specification_length_for_supplier_long_fee(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=98,
            group_no='PG20260522001',
            request_id=78,
            request_no='PR20260522165453',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='mold-base',
            mold_no='M260022',
            receive_mode='company_warehouse',
            receive_site_id=None,
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            delivery_date=datetime(2026, 5, 22, 0, 0, 0),
            group_status='pending_supplier_confirm',
        )
        details = [
            SimpleNamespace(
                request_detail_id=1044,
                material_no='U1-01',
                material_name='upper plate',
                specification='1400L*1450W*40T',
                material_mark='45#',
                part_name=None,
                group_quantity=1,
            ),
        ]
        request_detail = SimpleNamespace(
            id=1044,
            material_mark='45#',
            specification='1400L*1450W*40T',
            length=None,
            quantity=1,
            weight=100,
        )
        steel_price = SimpleNamespace(id=25, supplier_id=920208, unit_price=5.9)
        long_fee_rule = SimpleNamespace(id=6, length_start=800, length_end=5000, fee_price=160)

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[
                    self._group_candidate_payload(
                        request_id=78,
                        split_group_id=98,
                        group_uid='MS-78-98',
                        biz_type='steel_plate',
                        category_name='mold-base',
                        partner_id=920208,
                        partner_name='kebo',
                        rank_no=1,
                        total_score=100,
                        match_reason='category_config',
                        detail_ids=[1044],
                    ),
                ]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[steel_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[long_fee_rule]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierSplitCategoryConfigDao.list_by_category',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 98)

        self.assertEqual(result.candidates[0].price, 750.0)

    async def test_get_group_detail_rebuild_keeps_group_state_available_after_candidate_rebuild(self):
        class ExpiringGroup:
            def __init__(self):
                self._expired = False
                self.request_no = 'PR20260513100956'
                self.supplier_id = None
                self.supplier_name = None
                self.mold_no = 'M260013-P3'
                self.receive_mode = 'company_warehouse'
                self.detail_count = 1
                self.total_quantity = 1
                self.total_amount = 0
                self.group_status = 'pending_supplier_confirm'
                self.biz_type = 'steel_plate'
                self.category_name = 'part'

            def expire(self):
                self._expired = True

            @property
            def id(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 37

            @property
            def group_no(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 'PG20260513001'

            @property
            def request_id(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 66

        group = ExpiringGroup()

        async def expire_group_on_commit():
            group.expire()

        db = SimpleNamespace(commit=AsyncMock(side_effect=expire_group_on_commit))
        detail = SimpleNamespace(
            request_detail_id=584,
            material_no='U1-01',
            material_name='test',
            specification='1400L*1450W*40T',
            part_name=None,
            group_quantity=1,
        )
        detail_candidate = SimpleNamespace(
            partner_id=920216,
            partner_name='supplier-a',
            rank_no=1,
            match_score=70,
            price_score=10,
            delivery_score=8,
            quality_score=8,
            cooperation_score=6,
            total_score=102,
            source_type='match_rule',
            match_reason='rule-19',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=self._group_candidate_payloads_from_candidates(
                    request_id=66,
                    split_group_id=37,
                    group_uid='MS-66-37',
                    biz_type='steel_plate',
                    category_name='part',
                    candidates=[detail_candidate],
                    detail_ids=[584],
                )),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 37)

        self.assertEqual(result.group_id, 37)
        self.assertEqual(result.group_no, 'PG20260513001')
        self.assertEqual(len(result.candidates), 1)
        db.commit.assert_not_awaited()

    async def test_get_group_detail_rebuild_uses_detail_snapshot_after_pricing_awaits(self):
        class ExpiringDetail:
            def __init__(self):
                self._expired = False
                self.material_no = 'U1-01'
                self.material_name = 'test'
                self.specification = '1400L*1450W*40T'
                self.part_name = None
                self.group_quantity = 1

            def expire(self):
                self._expired = True

            @property
            def request_detail_id(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 584

        db = SimpleNamespace()
        group = SimpleNamespace(
            id=38,
            group_no='PG20260513002',
            request_id=66,
            request_no='PR20260513100956',
            supplier_id=None,
            supplier_name=None,
            mold_no='M260013-P3',
            receive_mode=None,
            detail_count=1,
            total_quantity=1,
            total_amount=0,
            group_status='pending_supplier_confirm',
            biz_type='steel_plate',
            category_name='part',
        )
        detail = ExpiringDetail()
        detail_candidate = SimpleNamespace(
            partner_id=920216,
            partner_name='supplier-a',
            rank_no=1,
            match_score=70,
            price_score=10,
            delivery_score=8,
            quality_score=8,
            cooperation_score=6,
            total_score=102,
            source_type='match_rule',
            match_reason='rule-19',
        )

        async def resolve_pricing_and_expire(_db, _group, _details):
            detail.expire()
            return {
                'detail_rows': [
                    {
                        'request_detail_id': 584,
                        'material_no': 'U1-01',
                        'material_name': 'test',
                        'specification': '1400L*1450W*40T',
                        'part_name': None,
                        'group_quantity': 1,
                        'total_price': 0,
                    }
                ],
                'group_total_amount': 0,
            }

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch.object(
                PurchaseDecisionService,
                '_resolve_group_pricing',
                AsyncMock(side_effect=resolve_pricing_and_expire),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=self._group_candidate_payloads_from_candidates(
                    request_id=66,
                    split_group_id=38,
                    group_uid='MS-66-38',
                    biz_type='steel_plate',
                    category_name='part',
                    candidates=[detail_candidate],
                    detail_ids=[584],
                )),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 38)

        self.assertEqual(result.group_id, 38)
        self.assertEqual(len(result.candidates), 1)

    async def test_get_group_detail_rebuild_uses_group_snapshot_after_candidate_rebuild_commits(self):
        class ExpiringGroup:
            def __init__(self):
                self._expired = False
                self.id = 39
                self.group_no = 'PG20260513003'
                self.request_no = 'PR20260513100957'
                self.supplier_id = None
                self.supplier_name = None
                self.mold_no = 'M260013-P3'
                self.receive_mode = None
                self.detail_count = 1
                self.total_quantity = 1
                self.total_amount = 0
                self.group_status = 'pending_supplier_confirm'
                self.current_stage_code = None
                self.abnormal_flag = False
                self.abnormal_reason = None
                self.frozen_flag = False
                self.order_no = None

            def expire(self):
                self._expired = True

            @property
            def request_id(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 67

            @property
            def group_uid(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 'MS-67-39'

            @property
            def biz_type(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 'steel_plate'

            @property
            def category_name(self):
                if self._expired:
                    raise MissingGreenlet("greenlet_spawn has not been called; can't call await_only() here.")
                return 'part'

        db = SimpleNamespace()
        group = ExpiringGroup()
        detail = SimpleNamespace(
            request_detail_id=584,
            material_no='U1-01',
            material_name='test',
            specification='1400L*1450W*40T',
            part_name=None,
            group_quantity=1,
        )
        detail_candidate = SimpleNamespace(
            partner_id=920216,
            partner_name='supplier-a',
            rank_no=1,
            match_score=70,
            price_score=10,
            delivery_score=8,
            quality_score=8,
            cooperation_score=6,
            total_score=102,
            source_type='match_rule',
            match_reason='rule-19',
        )

        async def build_payloads_and_expire(*_args, **_kwargs):
            group.expire()
            return self._group_candidate_payloads_from_candidates(
                request_id=67,
                split_group_id=39,
                group_uid='MS-67-39',
                biz_type='steel_plate',
                category_name='part',
                candidates=[detail_candidate],
                detail_ids=[584],
            )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch.object(
                PurchaseDecisionService,
                '_resolve_group_pricing',
                AsyncMock(return_value={
                    'detail_rows': [
                        {
                            'request_detail_id': 584,
                            'material_no': 'U1-01',
                            'material_name': 'test',
                            'specification': '1400L*1450W*40T',
                            'part_name': None,
                            'group_quantity': 1,
                            'total_price': 0,
                        }
                    ],
                    'group_total_amount': 0,
                }),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(side_effect=build_payloads_and_expire),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 39)

        self.assertEqual(result.group_id, 39)
        self.assertEqual(len(result.candidates), 1)

    async def test_get_group_detail_exposes_abnormal_status_fields(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=6,
            group_no='PG20260512001',
            request_id=101,
            request_no='PR101',
            supplier_id=None,
            supplier_name=None,
            mold_no='M-101',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=2,
            total_amount=0,
            group_status='pending_supplier_confirm',
            current_stage_code='supplier_decision',
            abnormal_flag=True,
            abnormal_reason='supplier_candidate_missing',
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 6)

        self.assertTrue(result.abnormal_flag)
        self.assertEqual(result.abnormal_reason, 'supplier_candidate_missing')
        self.assertEqual(result.current_stage_code, 'supplier_decision')

    async def test_confirm_group_decision_advances_group_to_place_order(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=15,
            group_no='PG20260509001',
            request_id=18,
            supplier_id=920201,
            group_status='pending_supplier_confirm',
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.UnifiedProcurementFlowService.build_group_flow_fields',
                return_value={
                    'current_stage_code': 'place_order',
                    'stage_snapshot': {'currentStageCode': 'place_order', 'nodes': []},
                    'abnormal_flag': False,
                    'abnormal_reason': None,
                    'abnormal_note': None,
                    'frozen_flag': False,
                },
            ) as build_flow,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=15,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 20, 10, 0, 0),
                    pricingMode='fixed',
                    suggestedPrice=100,
                    finalConfirmedPrice=98,
                    pricingRemark='ok',
                ),
                operator_id=7,
                operator_name='采购员A',
            )

        build_flow.assert_called_once()
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['current_stage_code'], 'place_order')
        self.assertEqual(update_dict['stage_snapshot']['currentStageCode'], 'place_order')
        self.assertFalse(update_dict['frozen_flag'])

    async def test_confirm_group_decision_clears_resolved_steel_price_exception(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=38,
            group_no='PG20260513002',
            request_id=66,
            supplier_id=920216,
            supplier_name='昆山楚汇特钢材有限公司',
            group_status='pending_pricing_confirm',
            abnormal_flag=True,
            abnormal_reason='steel_price_missing',
            abnormal_note='No approved steel weight price matched',
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=38,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 15, 0, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=100,
                    pricingRemark='manual price confirmed',
                ),
                operator_id=7,
                operator_name='tester',
            )

        update_dict = update_group.await_args.args[2]
        self.assertFalse(update_dict['abnormal_flag'])
        self.assertIsNone(update_dict['abnormal_reason'])
        self.assertIsNone(update_dict['abnormal_note'])

    async def test_confirm_group_decision_clears_resolved_hardware_price_exception(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=39,
            group_no='PG20260513003',
            request_id=67,
            supplier_id=920214,
            supplier_name='Hardware Supplier',
            biz_type='hardware_standard',
            group_status='pending_pricing_confirm',
            abnormal_flag=True,
            abnormal_reason='hardware_price_missing',
            abnormal_note='No approved hardware price matched',
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=39,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 15, 0, 0, 0),
                    pricingMode='detail_sum',
                    finalConfirmedPrice=37,
                    pricingRemark='approved hardware quote confirmed',
                ),
                operator_id=7,
                operator_name='tester',
            )

        update_dict = update_group.await_args.args[2]
        self.assertFalse(update_dict['abnormal_flag'])
        self.assertIsNone(update_dict['abnormal_reason'])
        self.assertIsNone(update_dict['abnormal_note'])

    async def test_confirm_group_decision_keeps_group_no_after_commit_expiration(self):
        class ExpiringGroup:
            def __init__(self):
                self.id = 1
                self.supplier_id = 9
                self.supplier_name = '渚涘簲鍟咥'
                self.group_status = 'pending_delivery_confirm'
                self._expired = False

            def expire(self):
                self._expired = True

            @property
            def group_no(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return 'PG20260429001'

        group = ExpiringGroup()

        async def expire_group_on_commit():
            group.expire()

        db = SimpleNamespace(commit=AsyncMock(side_effect=expire_group_on_commit), rollback=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=1,
                payload=PurchaseDecisionConfirmModel(
                    deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='鎸夌粍鎬讳环',
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_no, 'PG20260429001')
        db.commit.assert_awaited_once()

    async def test_create_purchase_order_from_group_rejects_missing_request(self):
        group = SimpleNamespace(
            id=19,
            request_id=48,
            request_no='PR202604300001',
            supplier_id=9,
            supplier_name='渚涘簲鍟咥',
            mold_id=3,
            mold_no='M-01',
            receive_mode='company_warehouse',
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=100,
            pricing_remark='鎸夌粍鎬讳环',
            group_status='decision_confirmed',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            with self.assertRaisesRegex(ValueError, '采购申请'):
                await PurchaseDecisionService.create_purchase_order_from_group_services(
                    SimpleNamespace(),
                    group_id=19,
                    operator_id=7,
                    operator_name='tester',
                )

        list_group_details.assert_not_awaited()
        create_orders.assert_not_awaited()

    async def test_create_purchase_order_from_group_rejects_abnormal_group(self):
        group = SimpleNamespace(
            id=20,
            request_id=49,
            request_no='PR202605120001',
            supplier_id=9,
            supplier_name='渚涘簲鍟咥',
            mold_id=3,
            mold_no='M-02',
            receive_mode='company_warehouse',
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=100,
            pricing_remark='price missing',
            group_status='decision_confirmed',
            abnormal_flag=True,
            abnormal_reason='steel_price_missing',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=49, request_no='PR202605120001')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            with self.assertRaisesRegex(ValueError, '异常'):
                await PurchaseDecisionService.create_purchase_order_from_group_services(
                    SimpleNamespace(),
                    group_id=20,
                    operator_id=7,
                    operator_name='tester',
                )

        list_group_details.assert_not_awaited()
        create_orders.assert_not_awaited()

    async def test_create_purchase_order_from_group_reuses_ordered_group(self):
        group = SimpleNamespace(
            id=30,
            group_no='PG20260605030',
            request_id=60,
            request_no='PR202606050001',
            supplier_id=9,
            supplier_name='Supplier A',
            mold_id=3,
            mold_no='M-30',
            receive_mode='company_warehouse',
            detail_count=2,
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 6, 5, 8, 0, 0),
            final_confirmed_price=1234.5,
            group_status='ordered',
            abnormal_flag=False,
            order_id=7030,
            order_no='PO20260605030',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(),
            ) as get_request,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            result = await PurchaseDecisionService.create_purchase_order_from_group_services(
                SimpleNamespace(),
                group_id=30,
                operator_id=7,
                operator_name='tester',
            )

        self.assertEqual(result.order_count, 1)
        self.assertEqual(result.orders[0].order_id, 7030)
        self.assertEqual(result.orders[0].order_no, 'PO20260605030')
        get_request.assert_not_awaited()
        list_group_details.assert_not_awaited()
        create_orders.assert_not_awaited()

    async def test_create_purchase_order_from_group_resolves_mold_id_from_mold_no(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=21,
            group_no='PG20260513001',
            request_id=50,
            request_no='PR202605130001',
            supplier_id=9,
            supplier_name='Supplier A',
            mold_id=None,
            mold_no='M260013-P3',
            receive_mode='company_warehouse',
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=100,
            pricing_remark='ok',
            group_status='decision_confirmed',
            abnormal_flag=False,
            abnormal_reason=None,
        )
        detail = SimpleNamespace(
            request_detail_id=501,
            material_no='U1-01',
            material_name='Upper Plate',
            specification='1400L*1450W*40T',
            part_name='Upper',
            group_quantity=1,
            unit_price=100,
            total_price=100,
        )
        order_result = SimpleNamespace(orders=[SimpleNamespace(order_id=7001, order_no='PO20260513001')])

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=50, request_no='PR202605130001')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.MoldDao.get_mold_by_mold_no',
                AsyncMock(return_value=SimpleNamespace(id=921259, mold_no='M260013-P3')),
            ) as get_mold_by_mold_no,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.sync_status_by_detail_services',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(return_value=order_result),
            ) as create_orders,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.mark_group_ordered',
                AsyncMock(),
            ) as mark_group_ordered,
        ):
            await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=21,
                operator_id=7,
                operator_name='tester',
            )

        list_group_details.assert_awaited_once()
        get_mold_by_mold_no.assert_awaited_once()
        group_payload = create_orders.await_args.args[1][0]
        self.assertEqual(group_payload['order_no'], 'PO20260513001')
        self.assertEqual(group_payload['mold_id'], 921259)
        self.assertEqual(group_payload['mold_no'], 'M260013-P3')
        self.assertEqual(group_payload['details'][0]['mold_id'], 921259)
        self.assertEqual(group_payload['details'][0]['mold_no'], 'M260013-P3')
        mark_group_ordered.assert_awaited_once()

    async def test_create_purchase_order_from_group_uses_decision_stage_recalculated_detail_prices(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=22,
            group_no='PG20260513002',
            request_id=51,
            request_no='PR202605130002',
            supplier_id=9,
            supplier_name='Supplier A',
            mold_id=None,
            mold_no='M260013-P3',
            receive_mode=None,
            total_quantity=4,
            total_amount=0,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=119.24,
            pricing_remark='decision price',
            group_status='decision_confirmed',
            abnormal_flag=False,
            abnormal_reason=None,
            biz_type='steel_plate',
        )
        detail = SimpleNamespace(
            request_detail_id=5601,
            material_no='U1-01',
            material_name='Upper Plate',
            specification='50L*150W*85.8T',
            part_name='Upper',
            group_quantity=4,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5601,
            material_mark='45#',
            specification='50L*150W*85.8T',
            length=50,
            quantity=4,
            weight=20.21,
        )
        steel_price = SimpleNamespace(id=1, supplier_id=920216, unit_price=5.9)
        order_result = SimpleNamespace(orders=[SimpleNamespace(order_id=7002, order_no='PO20260513002')])

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=51, request_no='PR202605130002')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_price_rows',
                AsyncMock(return_value=[steel_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.MoldDao.get_mold_by_mold_no',
                AsyncMock(return_value=SimpleNamespace(id=921259, mold_no='M260013-P3')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.sync_status_by_detail_services',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(return_value=order_result),
            ) as create_orders,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.mark_group_ordered',
                AsyncMock(),
            ),
        ):
            await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=22,
                operator_id=7,
                operator_name='tester',
            )

        group_payload = create_orders.await_args.args[1][0]
        self.assertEqual(group_payload['order_no'], 'PO20260513002')
        detail_payload = group_payload['details'][0]
        self.assertEqual(detail_payload['mold_id'], 921259)
        self.assertEqual(detail_payload['mold_no'], 'M260013-P3')
        self.assertEqual(detail_payload['unit_price'], 5.9)
        self.assertEqual(detail_payload['total_price'], 119.24)

    async def test_create_purchase_order_from_group_uses_supplier_quote_prices(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=25,
            group_no='PG20260626025',
            request_id=55,
            request_no='PR20260626130719',
            supplier_id=920217,
            supplier_name='青岛邓澳模具制造有限公司',
            mold_id=None,
            mold_no='M250238-P4',
            receive_mode='company_warehouse',
            total_quantity=1,
            total_amount=0,
            delivery_date=datetime(2026, 7, 10, 8, 0, 0),
            pricing_mode='supplier_quote',
            final_confirmed_price=8,
            pricing_remark='supplier quote',
            group_status='decision_confirmed',
            abnormal_flag=False,
            abnormal_reason=None,
            biz_type='hardware_standard',
        )
        detail = SimpleNamespace(
            request_detail_id=81301,
            material_no='M250238-P4-A01',
            material_name='顶料销',
            specification='M250238-P4-A01',
            part_name='顶料销',
            group_quantity=1,
            unit_price=None,
            total_price=0,
        )
        order_result = SimpleNamespace(orders=[SimpleNamespace(order_id=7025, order_no='PO20260626025')])

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=55, request_no='PR20260626130719')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch.object(
                PurchaseDecisionService,
                '_resolve_group_pricing',
                AsyncMock(
                    return_value={
                        'detail_rows': [
                            {
                                'request_detail_id': 81301,
                                'material_no': 'M250238-P4-A01',
                                'material_name': '顶料销',
                                'specification': 'M250238-P4-A01',
                                'group_quantity': 1,
                                'unit_price': None,
                                'total_price': 0,
                            }
                        ],
                        'group_total_amount': None,
                    }
                ),
            ),
            patch.object(
                PurchaseDecisionOrderService,
                '_load_supplier_quote_for_group',
                AsyncMock(
                    return_value={
                        'finalConfirmedPrice': 8,
                        'linePrices': [{'detailIndex': 1, 'quotedPrice': 8}],
                    }
                ),
            ) as load_quote,
            patch(
                'module_admin.service.purchase_decision_service.MoldDao.get_mold_by_mold_no',
                AsyncMock(return_value=SimpleNamespace(id=921259, mold_no='M250238-P4')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.sync_status_by_detail_services',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(return_value=order_result),
            ) as create_orders,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.mark_group_ordered',
                AsyncMock(),
            ),
        ):
            await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=25,
                operator_id=7,
                operator_name='tester',
            )

        load_quote.assert_awaited_once()
        self.assertEqual(load_quote.await_args.kwargs['group_id'], 25)
        self.assertEqual(load_quote.await_args.kwargs['supplier_id'], 920217)
        group_payload = create_orders.await_args.args[1][0]
        self.assertEqual(group_payload['total_amount'], 8)
        self.assertEqual(group_payload['details'][0]['unit_price'], 8)
        self.assertEqual(group_payload['details'][0]['total_price'], 8)

    async def test_supplier_quote_loader_keeps_closed_replied_quote(self):
        replied_dispatch = SimpleNamespace(
            reply={
                'quoteResults': [
                    {
                        'finalConfirmedPrice': 8,
                        'linePrices': [{'requestDetailId': 81301, 'quotedPrice': 8}],
                    }
                ]
            }
        )
        empty_dispatch = SimpleNamespace(reply=None)
        db = SimpleNamespace(execute=AsyncMock(return_value=_FakeDbResult([empty_dispatch, replied_dispatch])))

        result = await PurchaseDecisionOrderService._load_supplier_quote_for_group(
            db,
            group_id=25,
            supplier_id=920217,
        )

        self.assertEqual(result['finalConfirmedPrice'], 8)
        self.assertEqual(result['linePrices'][0]['quotedPrice'], 8)

    async def test_create_purchase_order_from_group_recalculates_hardware_detail_price(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=23,
            group_no='PG20260513003',
            request_id=52,
            request_no='PR202605130003',
            supplier_id=9,
            supplier_name='Supplier A',
            mold_id=None,
            mold_no='M260013-P3',
            receive_mode='company_warehouse',
            total_quantity=2,
            total_amount=0,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=25.0,
            pricing_remark='hardware decision price',
            group_status='decision_confirmed',
            abnormal_flag=False,
            abnormal_reason=None,
            biz_type='hardware_standard',
        )
        detail = SimpleNamespace(
            request_detail_id=5602,
            material_no='GP-20-120',
            material_name='Guide Pin',
            specification='20x120',
            part_name='Guide',
            group_quantity=2,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5602,
            material_no='GP-20-120',
            material_name='Guide Pin',
            specification='20x120',
            brand='MISUMI',
            quantity=2,
        )
        hardware_price = SimpleNamespace(
            id=901,
            material_no='GP-20-120',
            material_name='Guide Pin',
            specification='20x120',
            brand='MISUMI',
            unit_price=12.5,
            supplier_id=920208,
            supplier_name='MISUMI Supplier',
        )
        order_result = SimpleNamespace(orders=[SimpleNamespace(order_id=7003, order_no='PO20260513003')])

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=52, request_no='PR202605130003')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.MoldDao.get_mold_by_mold_no',
                AsyncMock(return_value=SimpleNamespace(id=921259, mold_no='M260013-P3')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_hardware_price_rows',
                AsyncMock(return_value=[hardware_price]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.mark_group_ordered',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailService.sync_tracking_for_request_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.sync_status_by_detail_services',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(return_value=order_result),
            ) as create_orders,
        ):
            await PurchaseDecisionService.create_purchase_order_from_group_services(
                db,
                group_id=23,
                operator_id=7,
                operator_name='tester',
            )

        group_payload = create_orders.await_args.args[1][0]
        self.assertEqual(group_payload['order_no'], 'PO20260513003')
        detail_payload = group_payload['details'][0]
        self.assertEqual(detail_payload['unit_price'], 12.5)
        self.assertEqual(detail_payload['total_price'], 25.0)

    async def test_create_purchase_order_from_group_rejects_missing_effective_price_and_requires_inquiry(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        group = SimpleNamespace(
            id=24,
            group_no='PG20260513004',
            request_id=53,
            request_no='PR202605130004',
            supplier_id=9,
            supplier_name='Supplier A',
            mold_id=None,
            mold_no='M260013-P3',
            receive_mode='company_warehouse',
            total_quantity=2,
            total_amount=0,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=25.0,
            pricing_remark='expired hardware price',
            group_status='decision_confirmed',
            abnormal_flag=False,
            abnormal_reason=None,
            biz_type='hardware_standard',
        )
        detail = SimpleNamespace(
            request_detail_id=5603,
            material_no='GP-20-121',
            material_name='Guide Pin',
            specification='20x121',
            part_name='Guide',
            group_quantity=2,
            unit_price=None,
            total_price=0,
        )
        request_detail = SimpleNamespace(
            id=5603,
            material_no='GP-20-121',
            material_name='Guide Pin',
            specification='20x121',
            brand='MISUMI',
            quantity=2,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id_for_update',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=53, request_no='PR202605130004')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderDao.get_purchase_order_entity_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_ids',
                AsyncMock(return_value=[request_detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseWorkbenchService._load_active_hardware_price_rows',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            with self.assertRaisesRegex(ValueError, '发起询价'):
                await PurchaseDecisionService.create_purchase_order_from_group_services(
                    db,
                    group_id=24,
                    operator_id=7,
                    operator_name='tester',
                )

        create_orders.assert_not_awaited()

    async def test_get_group_detail_reorders_group_candidates_by_receive_site_priority(self):
        db = SimpleNamespace(commit=AsyncMock())
        group = SimpleNamespace(
            id=38,
            group_no='PG20260513002',
            request_id=67,
            request_no='PR20260513101001',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            category_name='parts',
            mold_no='M260013-P4',
            receive_mode='direct_to_outsource',
            receive_site_id=88,
            receive_site_name='昆山委外点',
            receive_site_type='outsource',
            receive_address_snapshot='江苏省苏州市昆山市张浦镇',
            detail_count=1,
            total_quantity=10,
            total_amount=0,
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=600,
            material_no='GL-01',
            material_name='Steel',
            specification='20x30',
            part_name=None,
            group_quantity=10,
        )
        detail_candidates = [
            SimpleNamespace(
                partner_id=1,
                partner_name='青岛供应商',
                rank_no=1,
                match_score=70,
                price_score=10,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=102,
                source_type='match_rule',
                match_reason='rule#1',
            ),
            SimpleNamespace(
                partner_id=2,
                partner_name='昆山供应商',
                rank_no=2,
                match_score=68,
                price_score=9,
                delivery_score=8,
                quality_score=8,
                cooperation_score=6,
                total_score=99,
                source_type='match_rule',
                match_reason='rule#2',
            ),
        ]
        site_priorities = [
            SimpleNamespace(supplier_id=2, receive_site_id=88, priority_level=1, priority_type='preferred', remark='same city'),
            SimpleNamespace(supplier_id=1, receive_site_id=88, priority_level=2, priority_type='backup', remark='cross province'),
        ]
        partners = [
            SimpleNamespace(id=1, province_code='370000', city_code='370200', district_code=None, address='青岛'),
            SimpleNamespace(id=2, province_code='320000', city_code='320500', district_code=None, address='昆山'),
        ]
        receive_site = SimpleNamespace(id=88, province_code='320000', city_code='320500', district_code=None, address='昆山')

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=self._group_candidate_payloads_from_candidates(
                    request_id=67,
                    split_group_id=38,
                    group_uid='MS-67-38',
                    biz_type='steel_plate',
                    category_name='parts',
                    candidates=detail_candidates,
                    detail_ids=[600],
                )),
            ),
            patch(
                'module_admin.service.purchase_decision_service.SupplierReceiveSitePriorityDao.list_by_receive_site_and_suppliers',
                AsyncMock(return_value=site_priorities),
            ),
            patch(
                'module_admin.service.purchase_decision_service.ReceiveSiteDao.get_by_id',
                AsyncMock(return_value=receive_site),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PartnerDao.list_partners_by_ids',
                AsyncMock(return_value=partners),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 38)

        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[0].partner_id, 2)
        self.assertEqual(result.candidates[0].site_priority_level, 1)
        self.assertEqual(result.candidates[0].ranking_reason, 'receive_site_priority')
        self.assertEqual(result.candidates[1].partner_id, 1)
        self.assertEqual(result.receive_site_id, 88)
        self.assertEqual(result.receive_site_name, '昆山委外点')
        self.assertEqual(result.receive_site_type, 'outsource')

    async def test_get_group_detail_uses_factory_fallback_label_when_legacy_group_has_no_receive_site(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=39,
            group_no='PG20260513003',
            request_id=68,
            request_no='PR20260513101002',
            supplier_id=None,
            supplier_name=None,
            biz_type='steel_plate',
            mold_no='M260013-P5',
            receive_mode='company_warehouse',
            receive_site_id=None,
            receive_site_name=None,
            receive_site_type=None,
            receive_address_snapshot=None,
            detail_count=0,
            total_quantity=0,
            total_amount=0,
            group_status='pending_supplier_confirm',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 39)

        self.assertIsNone(result.receive_site_id)
        self.assertEqual(result.receive_site_name, '本厂默认仓')
        self.assertEqual(result.receive_site_type, 'factory')


if __name__ == '__main__':
    unittest.main()
