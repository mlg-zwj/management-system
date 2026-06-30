import sys
import types
import unittest
from decimal import Decimal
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


class _FakeAsyncEngine:
    class _BeginContext:
        async def __aenter__(self):
            return SimpleNamespace(execute=AsyncMock())

        async def __aexit__(self, exc_type, exc, tb):
            return False

    def begin(self):
        return self._BeginContext()


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
config_database_stub.async_engine = _FakeAsyncEngine()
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

from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from module_admin.service.purchase_workbench_summary_service import PurchaseWorkbenchSummaryService
from module_admin.service.purchase_workbench_overview_snapshot_service import PurchaseWorkbenchOverviewSnapshotService
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_split_grouping_service import PurchaseSplitGroupingService


class _FakeMappingResult:
    def __init__(self, rows=None):
        self._rows = rows or []

    def mappings(self):
        return self

    def all(self):
        return self._rows


class _CaptureExecuteDb:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.statement = None

    async def execute(self, statement):
        self.statement = statement
        return _FakeMappingResult(self.rows)


class _FakeScalarResult:
    def __init__(self, rows=None):
        self._rows = rows or []

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _CaptureScalarExecuteDb:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        return _FakeScalarResult(self.rows)


class PurchaseWorkbenchServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_derive_category_name_does_not_emit_internal_unmatched_placeholder(self):
        self.assertIsNone(PurchaseWorkbenchService._derive_category_name({}))
        self.assertIsNone(PurchaseSplitGroupingService._derive_category_name({}))
        self.assertEqual(
            PurchaseWorkbenchService._derive_category_name({'category_name': '钢料'}),
            '钢料',
        )
        self.assertEqual(
            PurchaseSplitGroupingService._build_group_key(
                supplier_id=None,
                mold_id=None,
                receive_mode='company_warehouse',
                biz_type='steel_plate',
                category_name=None,
                mold_no='M-01',
            ),
            'pc:steel_plate:no_category:M-01:company_warehouse',
        )

    def test_split_pricing_logic_is_owned_by_pricing_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        pricing_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_split_pricing_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSplitPricingService._enrich_rows_with_split_pricing', workbench_service)
        for marker in [
            'class PurchaseSplitPricingService:',
            'async def _load_active_steel_price_rows',
            'async def _load_active_hardware_price_rows',
            'def _calculate_split_total_price',
            'async def _enrich_rows_with_split_pricing',
        ]:
            self.assertIn(marker, pricing_service)

        for marker in [
            "final_price_source or f\"hardware_price:{getattr(matched_price, 'id', '')}\"",
            "final_price_source or ('steel_weight_price+steel_long_fee' if long_fee_price else 'steel_weight_price')",
            'select(ProcureSteelLongFeeRule)',
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, pricing_service)

    def test_split_grouping_logic_is_owned_by_grouping_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        grouping_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_split_grouping_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSplitGroupingService._build_workbench_split_groups', workbench_service)
        for marker in [
            'class PurchaseSplitGroupingService:',
            'def _build_group_key',
            'def _build_split_candidates_from_workbench_rows',
            'def _build_workbench_split_groups',
        ]:
            self.assertIn(marker, grouping_service)

        for marker in [
            "base_key = f'pc:{normalized_biz_type}:{normalized_category}:{normalized_mold}:{receive_mode}'",
            "abnormal_reason = 'hardware_price_missing'",
            "group['detail_count'] += 1",
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, grouping_service)

    def test_split_auto_route_logic_is_owned_by_auto_route_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        auto_route_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_split_auto_route_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseSplitAutoRouteService._auto_route_confirmed_split_groups', workbench_service)
        for marker in [
            'class PurchaseSplitAutoRouteService:',
            'def _load_action_service',
            'async def _auto_route_confirmed_split_groups',
            "payload['createOrder'] = True",
        ]:
            self.assertIn(marker, auto_route_service)

        for marker in [
            'from module_admin.service.procurement_agent_action_service import ProcurementAgentActionService',
            "message='已有价格，已自动生成采购订单并派发供应商接单'",
            "payload['autoAwardPriced'] = True",
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, auto_route_service)

    def test_split_workbench_logic_is_owned_by_split_workbench_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        split_workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_split_workbench_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSplitWorkbenchService.get_split_workbench_detail_services',
            'PurchaseSplitWorkbenchService.list_split_workbench_rows_services',
            'PurchaseSplitWorkbenchService._load_request_detail_rows',
            'PurchaseSplitWorkbenchService._decorate_rule_match_snapshots',
            'PurchaseSplitWorkbenchService._build_split_workbench_row',
        ]:
            self.assertIn(marker, workbench_service)

        for marker in [
            'class PurchaseSplitWorkbenchService:',
            'async def _load_request_detail_rows',
            'async def _decorate_rule_match_snapshots',
            'def _build_workbench_pending_detail',
            'def _build_split_workbench_row',
            'async def get_split_workbench_detail_services',
            'async def list_split_workbench_rows_services',
        ]:
            self.assertIn(marker, split_workbench_service)

        for marker in [
            "PurchaseRequestDetail.material_mark.label('material_mark')",
            'dao.list_rules(',
            'PurchaseWorkbenchSplitDetailModel(',
            'PurchaseWorkbenchSplitRowModel(',
            'selected_matches = specific_matches if specific_matches else fallback_matches',
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, split_workbench_service)

    def test_split_workbench_submit_logic_is_owned_by_submit_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        submit_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_split_workbench_submit_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseSplitWorkbenchSubmitService._persist_group_supplier_candidates',
            'PurchaseSplitWorkbenchSubmitService._apply_group_assignments',
            'PurchaseSplitWorkbenchSubmitService.confirm_split_workbench_services',
        ]:
            self.assertIn(marker, workbench_service)

        for marker in [
            'class PurchaseSplitWorkbenchSubmitService:',
            'async def _persist_group_supplier_candidates',
            'def _apply_group_assignments',
            'def _validate_split_groups_have_receive_sites',
            'async def confirm_split_workbench_services',
        ]:
            self.assertIn(marker, submit_service)

        for marker in [
            'supplier_candidate_dao.delete_group_candidates_by_split_group_id',
            'group_supplier_candidate_service.build_payloads(',
            'split_group_dao.create_group(',
            'PurchaseDecisionSubmitGroupModel(',
            'await db.commit()',
            '五金有价格和无价格明细不能合并到同一拆单组',
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, submit_service)

    def test_workbench_summary_logic_is_owned_by_summary_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        summary_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_summary_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseWorkbenchSummaryService.get_summary_services', workbench_service)
        for marker in [
            'class PurchaseWorkbenchSummaryService:',
            'async def _load_arrival_rows',
            'async def _load_supplement_request_rows',
            'async def get_summary_services',
            'PurchaseWorkbenchMetricModel(',
        ]:
            self.assertIn(marker, summary_service)

        for marker in [
            'DesignChange.id.label',
            'PurchaseRequest.request_type.in_(cls.SUPPLEMENT_REQUEST_TYPES)',
            'PurchaseWorkbenchMetricModel(',
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, summary_service)

    async def test_get_summary_services_delegates_to_summary_service_with_facade(self):
        db = SimpleNamespace()
        expected = SimpleNamespace(summary='delegated')

        with patch.object(
            PurchaseWorkbenchSummaryService,
            'get_summary_services',
            AsyncMock(return_value=expected),
        ) as get_summary:
            result = await PurchaseWorkbenchService.get_summary_services(db)

        self.assertIs(result, expected)
        get_summary.assert_awaited_once_with(db, workbench_service=PurchaseWorkbenchService)

    def test_workbench_overview_logic_is_owned_by_overview_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        overview_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_overview_service.py'
        ).read_text(encoding='utf-8')
        display_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_overview_display_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseWorkbenchOverviewService.list_mold_overview_rows_services',
            'PurchaseWorkbenchOverviewService.get_mold_node_history_services',
            'PurchaseWorkbenchOverviewService._build_request_node',
        ]:
            self.assertIn(marker, workbench_service)

        for marker in [
            'class PurchaseWorkbenchOverviewService:',
            'def _build_request_node',
            'def _build_delivery_node',
            'async def list_mold_overview_rows_services',
            'async def get_mold_node_history_services',
            "path='/purchase/arrival-confirm'",
            "path='/purchase/supplierDeliveryException'",
        ]:
            self.assertIn(marker, overview_service)

        for marker in [
            'class PurchaseWorkbenchOverviewDisplayService:',
            'OVERVIEW_NODE_TITLES = {',
            'def _build_overview_node',
            'def _request_status_label',
            'def _order_status_label',
            'def _delivery_status_label',
            'def _inbound_status_label',
            'def _build_request_node',
            'def _build_exception_node',
            'PurchaseWorkbenchHistoryItemModel(',
        ]:
            self.assertIn(marker, display_service)

        for marker in [
            'PurchaseWorkbenchOverviewRowModel(',
            'PurchaseWorkbenchNodeHistoryModel(',
            "summary=f\"明细 {len(rows)} 条\"",
            "path='/purchase/arrival-confirm'",
            "path='/purchase/supplierDeliveryException'",
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, overview_service)

        for marker in [
            'PurchaseWorkbenchHistoryItemModel(',
            'PurchaseStatusRegistry.label_order_status',
            "return cls._build_overview_node('exception'",
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertNotIn(marker, overview_service)
            self.assertIn(marker, display_service)

    def test_workbench_overview_snapshot_logic_is_owned_by_snapshot_service(self):
        workbench_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_service.py'
        ).read_text(encoding='utf-8')
        snapshot_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_workbench_overview_snapshot_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseWorkbenchOverviewSnapshotService._load_order_overview_rows',
            'PurchaseWorkbenchOverviewSnapshotService._load_delivery_overview_rows',
            'PurchaseWorkbenchOverviewSnapshotService._load_inbound_overview_rows',
            'PurchaseWorkbenchOverviewSnapshotService._load_exception_overview_rows',
            'PurchaseWorkbenchOverviewSnapshotService._load_mold_overview_rows',
        ]:
            self.assertIn(marker, workbench_service)

        for marker in [
            'class PurchaseWorkbenchOverviewSnapshotService:',
            'async def _load_order_overview_rows',
            'async def _load_delivery_overview_rows',
            'async def _load_inbound_overview_rows',
            'async def _load_exception_overview_rows',
            'async def _load_mold_overview_rows',
            "PurchaseOrder.id.label('order_id')",
            "PurchaseSupplierDelivery.id.label('delivery_id')",
            "MaterialInbound.id.label('inbound_id')",
            "PurchaseSupplierDeliveryException.id.label('exception_id')",
            "Mold.id.label('mold_id')",
        ]:
            self.assertIn(marker, snapshot_service)

        for marker in [
            "PurchaseOrder.id.label('order_id')",
            "PurchaseSupplierDelivery.id.label('delivery_id')",
            "MaterialInbound.id.label('inbound_id')",
            "PurchaseSupplierDeliveryException.id.label('exception_id')",
            "Mold.id.label('mold_id')",
        ]:
            self.assertNotIn(marker, workbench_service)
            self.assertIn(marker, snapshot_service)

    async def test_workbench_overview_order_snapshot_loader_keeps_facade_path(self):
        db = SimpleNamespace()
        with patch.object(
            PurchaseWorkbenchOverviewSnapshotService,
            '_load_order_overview_rows',
            AsyncMock(return_value=[{'order_id': 1}]),
        ) as load_rows:
            rows = await PurchaseWorkbenchService._load_order_overview_rows(db)

        self.assertEqual(rows, [{'order_id': 1}])
        load_rows.assert_awaited_once_with(db)

    def test_resolve_steel_length_uses_longest_specification_dimension_when_length_missing(self):
        result = PurchaseWorkbenchService._resolve_steel_length(
            length=None,
            specification='47L*1050W*81T',
        )

        self.assertEqual(result, 1050)

    def test_candidate_payload_reports_missing_request_id(self):
        with self.assertRaisesRegex(ValueError, 'request_id'):
            PurchaseGroupSupplierCandidateService._base_payload(
                group={'id': 98, 'biz_type': 'steel_plate', 'category_name': 'mold-base'},
                supplier_id=920208,
                supplier_name='Kebo',
                source_type='category_config',
                rank_no=1,
                detail_ids=[1044],
                operator_id=1,
            )

    async def test_persist_group_supplier_candidates_uses_group_builder_without_detail_candidates(self):
        groups = [
            {
                "request_ids": [78],
                "group_uid": "MS-78-98",
                "biz_type": "steel_plate",
                "category_name": "mold-base",
                "details": [{"request_detail_id": 1044}, {"request_detail_id": 1045}],
            }
        ]
        persisted_groups = [{"id": 98}]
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
                "created_by": 1,
                "updated_by": 1,
            }
        ]

        with (
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads",
                AsyncMock(return_value=payloads),
            ) as build_payloads,
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.add_group_candidate",
                AsyncMock(),
            ) as add_group_candidate,
        ):
            await PurchaseWorkbenchService._persist_group_supplier_candidates(
                SimpleNamespace(execute=True),
                request_id=78,
                groups=groups,
                persisted_groups=persisted_groups,
                operator_id=1,
            )

        build_payloads.assert_awaited_once()
        self.assertEqual(build_payloads.await_args.kwargs['group']['request_id'], 78)
        add_group_candidate.assert_awaited_once()

    async def test_auto_route_confirmed_split_groups_dispatches_priced_group_to_acceptance(self):
        db = SimpleNamespace()
        action_service = SimpleNamespace(
            dispatch_quote=AsyncMock(
                return_value={
                    'autoRouted': True,
                    'dispatchId': 701,
                    'orderId': 300,
                    'order': {'orders': [{'orderNo': 'PO202606120008'}]},
                    'routePreview': {
                        'routeStatus': 'direct_award',
                        'recommendedSupplierId': 99,
                        'finalConfirmedPrice': 110,
                    },
                }
            )
        )
        with patch(
            'module_admin.service.purchase_split_auto_route_service.PurchaseSplitAutoRouteService._load_action_service',
            return_value=action_service,
        ):
            result = await PurchaseWorkbenchService._auto_route_confirmed_split_groups(
                db,
                groups=[
                    {
                        'process_type': 'direct_order',
                        'supplier_id': 88,
                        'delivery_date': '2026-06-15 00:00:00',
                        'pricing_mode': 'hardware_price',
                        'final_confirmed_price': 120,
                    }
                ],
                persisted_groups=[{'id': 5, 'group_no': 'PG20260612005'}],
                candidate_payloads_by_group_id={},
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result[0].strategy, 'direct_order')
        self.assertEqual(result[0].status, 'routed')
        self.assertEqual(result[0].dispatch_id, 701)
        self.assertEqual(result[0].order_id, 300)
        self.assertEqual(result[0].order_no, 'PO202606120008')
        route_payload = action_service.dispatch_quote.await_args.kwargs['payload']
        self.assertEqual(route_payload['supplierIds'], [88])
        self.assertTrue(route_payload['autoAwardPriced'])
        self.assertTrue(route_payload['createOrder'])

    async def test_auto_route_confirmed_split_groups_dispatches_unpriced_group_to_quote(self):
        db = SimpleNamespace()
        action_service = SimpleNamespace(
            dispatch_quote=AsyncMock(
                return_value={
                    'dispatchIds': [801, 802],
                    'routePreview': {'routeStatus': 'inquiry_required'},
                }
            )
        )
        with patch(
            'module_admin.service.purchase_split_auto_route_service.PurchaseSplitAutoRouteService._load_action_service',
            return_value=action_service,
        ):
            result = await PurchaseWorkbenchService._auto_route_confirmed_split_groups(
                db,
                groups=[
                    {
                        'process_type': 'inquiry_required',
                        'delivery_date': None,
                        'pricing_mode': None,
                        'final_confirmed_price': None,
                    }
                ],
                persisted_groups=[{'id': 6, 'group_no': 'PG20260612006'}],
                candidate_payloads_by_group_id={
                    6: [{'partner_id': 88}, {'partner_id': 89}],
                },
                operator_id=2,
                operator_name='buyer',
            )

        self.assertEqual(result[0].strategy, 'inquiry')
        self.assertEqual(result[0].status, 'routed')
        self.assertEqual(result[0].dispatch_ids, [801, 802])
        dispatch_payload = action_service.dispatch_quote.await_args.kwargs['payload']
        self.assertEqual(dispatch_payload['supplierIds'], [88, 89])
        self.assertTrue(dispatch_payload['autoAwardPriced'])

    async def test_auto_route_confirmed_split_groups_marks_blocked_quote_route(self):
        db = SimpleNamespace()
        action_service = SimpleNamespace(
            dispatch_quote=AsyncMock(
                return_value={
                    'blocked': True,
                    'routePreview': {'routeStatus': 'blocked'},
                }
            )
        )
        with patch(
            'module_admin.service.purchase_split_auto_route_service.PurchaseSplitAutoRouteService._load_action_service',
            return_value=action_service,
        ):
            result = await PurchaseWorkbenchService._auto_route_confirmed_split_groups(
                db,
                groups=[{'process_type': 'inquiry_required'}],
                persisted_groups=[{'id': 7, 'group_no': 'PG20260612007'}],
                candidate_payloads_by_group_id={7: [{'partner_id': 88}]},
                operator_id=2,
                operator_name='buyer',
            )

        self.assertEqual(result[0].strategy, 'inquiry')
        self.assertEqual(result[0].status, 'blocked')
        self.assertEqual(result[0].message, 'ERP 路由预览阻断，需人工处理')
        self.assertEqual(result[0].dispatch_ids, [])

    async def test_auto_route_confirmed_split_groups_marks_manual_review_quote_route(self):
        db = SimpleNamespace()
        action_service = SimpleNamespace(
            dispatch_quote=AsyncMock(
                return_value={
                    'manualReview': True,
                    'routePreview': {'routeStatus': 'manual_review'},
                }
            )
        )
        with patch(
            'module_admin.service.purchase_split_auto_route_service.PurchaseSplitAutoRouteService._load_action_service',
            return_value=action_service,
        ):
            result = await PurchaseWorkbenchService._auto_route_confirmed_split_groups(
                db,
                groups=[{'process_type': 'inquiry_required'}],
                persisted_groups=[{'id': 8, 'group_no': 'PG20260612008'}],
                candidate_payloads_by_group_id={8: [{'partner_id': 88}]},
                operator_id=2,
                operator_name='buyer',
            )

        self.assertEqual(result[0].strategy, 'inquiry')
        self.assertEqual(result[0].status, 'manual_review')
        self.assertEqual(result[0].message, 'ERP 路由预览要求人工复核，未自动发布询价')
        self.assertEqual(result[0].dispatch_ids, [])

    async def test_load_request_detail_rows_selects_material_mark_for_steel_weight_pricing(self):
        db = _CaptureExecuteDb()

        await PurchaseWorkbenchService._load_request_detail_rows(db)

        selected_keys = {column.key for column in db.statement.selected_columns}
        self.assertIn('material_mark', selected_keys)
        self.assertIn('length', selected_keys)

    async def test_load_active_steel_price_rows_matches_material_mark_case_insensitively(self):
        db = _CaptureScalarExecuteDb()

        await PurchaseWorkbenchService._load_active_steel_price_rows(db, material_mark='Cr12MoV')

        compiled_sql = str(db.statements[0].compile(compile_kwargs={'literal_binds': True}))
        self.assertIn('upper(procure_steel_price.material_mark) =', compiled_sql.lower())
        self.assertIn("upper('Cr12MoV')".lower(), compiled_sql.lower())
        self.assertIn('procure_steel_price.expire_date is null', compiled_sql.lower())
        self.assertIn('procure_steel_price.expire_date >= now()', compiled_sql.lower())

    async def test_load_active_steel_long_fee_rules_matches_material_mark_case_insensitively(self):
        db = _CaptureScalarExecuteDb()

        await PurchaseWorkbenchService._load_active_steel_long_fee_rules(
            db,
            supplier_id=920208,
            material_mark='Cr12MoV',
        )

        compiled_sql = str(db.statements[0].compile(compile_kwargs={'literal_binds': True}))
        self.assertIn('upper(procure_steel_long_fee_rule.material_mark) =', compiled_sql.lower())
        self.assertIn("upper('Cr12MoV')".lower(), compiled_sql.lower())
        self.assertIn('procure_steel_long_fee_rule.expire_date is null', compiled_sql.lower())
        self.assertIn('procure_steel_long_fee_rule.expire_date >= now()', compiled_sql.lower())

    async def test_load_active_hardware_price_rows_matches_material_name_or_no(self):
        db = _CaptureScalarExecuteDb()

        await PurchaseWorkbenchService._load_active_hardware_price_rows(
            db,
            material_no='GP-20-120',
            material_name='Guide Pin',
        )

        compiled_sql = str(db.statements[0].compile(compile_kwargs={'literal_binds': True}))
        self.assertIn('procure_hardware_price', compiled_sql.lower())
        self.assertIn('upper(procure_hardware_price.material_no)', compiled_sql.lower())
        self.assertIn('procure_hardware_price.expire_date is null', compiled_sql.lower())
        self.assertIn('procure_hardware_price.expire_date >= now()', compiled_sql.lower())

    def test_hardware_business_type_accepts_sheet_and_category_codes(self):
        self.assertTrue(PurchaseWorkbenchService._is_hardware_biz_type('hardware'))
        self.assertTrue(PurchaseWorkbenchService._is_hardware_biz_type('hardware_standard'))

    def test_build_workbench_pending_detail_excludes_decision_price_fields(self):
        detail = PurchaseWorkbenchService._build_workbench_pending_detail(
            {
                'detail_id': 701,
                'request_id': 9001,
                'request_no': 'PR9001',
                'material_no': 'MAT-701',
                'material_name': 'Steel plate',
                'specification': '10x20',
                'candidate_supplier_summary': 'Supplier A',
                'quantity': 2,
                'ordered_quantity': 0,
                'remaining_quantity': 2,
                'weight': 18.5,
                'unit_price': 6.2,
                'total_price': 114.7,
            }
        )

        self.assertEqual(detail.weight, 18.5)
        self.assertIsNone(detail.candidateSupplierSummary)
        self.assertIsNone(detail.unitPrice)
        self.assertEqual(detail.totalAmount, 0)

    def test_candidate_supplier_payload_to_workbench_model_exposes_source_fields(self):
        candidate = PurchaseWorkbenchService._candidate_supplier_payload_to_workbench_model(
            {
                'partner_id': 88,
                'partner_name': 'Supplier A',
                'rank_no': 1,
                'source_type': 'category_config',
                'match_rule_id': 3101,
                'match_reason': 'category_config',
                'ranking_reason': 'category_config',
                'metadata': {'supplierPriorityNo': 2},
            }
        )

        self.assertEqual(candidate.supplierId, 88)
        self.assertEqual(candidate.supplierName, 'Supplier A')
        self.assertEqual(candidate.rankNo, 1)
        self.assertEqual(candidate.sourceType, 'category_config')
        self.assertEqual(candidate.matchRuleId, 3101)
        self.assertEqual(candidate.supplierPriorityNo, 2)
        self.assertEqual(candidate.rankingReason, 'category_config')

    def test_build_workbench_group_model_accepts_candidate_supplier_model(self):
        candidate = PurchaseWorkbenchService._candidate_supplier_payload_to_workbench_model(
            {
                'supplier_id': 88,
                'supplier_name': 'Supplier A',
                'rank_no': 1,
            }
        )

        group = PurchaseWorkbenchService._build_workbench_group_model(
            {
                'group_key': 'pc:hardware:parts:M-1001:company_warehouse',
                'mold_id': None,
                'mold_no': 'M-1001',
                'biz_type': 'hardware',
                'category_name': 'parts',
                'receive_mode': 'company_warehouse',
                'detail_count': 1,
                'total_quantity': 2,
                'candidate_suppliers': [candidate],
                'details': [{'request_detail_id': 501}],
            }
        )

        self.assertEqual(group.candidateSuppliers[0].supplierId, 88)
        self.assertEqual(group.candidateSuppliers[0].supplierName, 'Supplier A')
        self.assertEqual(group.candidateSuppliers[0].rankNo, 1)

    def test_build_workbench_group_model_includes_receive_site_fields(self):
        group = PurchaseWorkbenchService._build_workbench_group_model(
            {
                'group_key': 'pc:steel_plate:parts:no_mold:direct_to_outsource',
                'mold_id': None,
                'mold_no': 'M-1001',
                'biz_type': 'steel_plate',
                'category_name': 'parts',
                'receive_mode': 'direct_to_outsource',
                'receive_site_id': 88,
                'receive_site_name': '昆山委外点',
                'receive_site_type': 'outsource',
                'receive_address_snapshot': '江苏省苏州市昆山市张浦镇',
                'detail_count': 1,
                'total_quantity': 2,
                'details': [{'request_detail_id': 501}],
            }
        )

        self.assertEqual(group.receiveSiteId, 88)
        self.assertEqual(group.receiveSiteName, '昆山委外点')
        self.assertEqual(group.receiveSiteType, 'outsource')
        self.assertEqual(group.receiveAddressSnapshot, '江苏省苏州市昆山市张浦镇')

    def test_build_split_candidates_keeps_receive_site_but_excludes_decision_fields(self):
        candidates = PurchaseWorkbenchService._build_split_candidates_from_workbench_rows(
            [
                {
                    'detail_id': 501,
                    'request_id': 9001,
                    'request_no': 'PR9001',
                    'quantity': 10,
                    'ordered_quantity': 6,
                    'remaining_quantity': 4,
                    'weight': 100,
                    'unit_price': Decimal('5.5'),
                    'supplier_id': None,
                    'supplier_name': None,
                    'candidate_suppliers': [{'supplier_id': 11, 'supplier_name': 'Supplier A'}],
                    'candidate_supplier_summary': 'Supplier A',
                    'mold_id': None,
                    'mold_no': 'M-9001',
                    'material_no': 'GL-9001',
                    'material_name': 'Steel Plate',
                    'material_mark': '45#',
                    'material_category': 'steel_plate',
                    'receive_mode': 'company_warehouse',
                    'receive_site_id': 88,
                    'receive_site_name': 'KS outsource',
                    'receive_site_type': 'outsource',
                    'receive_address_snapshot': 'KS address',
                }
            ]
        )

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['receive_site_id'], 88)
        self.assertEqual(candidates[0]['receive_site_name'], 'KS outsource')
        self.assertIsNone(candidates[0]['supplier_id'])
        self.assertIsNone(candidates[0]['supplier_name'])
        self.assertEqual(candidates[0]['candidate_suppliers'], [{'supplier_id': 11, 'supplier_name': 'Supplier A'}])
        self.assertEqual(candidates[0]['candidate_supplier_summary'], 'Supplier A')
        self.assertIsNone(candidates[0]['unit_price'])
        self.assertEqual(candidates[0]['total_price'], 0)
        self.assertEqual(candidates[0]['split_status'], 'grouped')
        self.assertFalse(candidates[0]['abnormal_flag'])
        self.assertIsNone(candidates[0]['abnormal_reason'])

    def test_build_split_candidates_marks_hardware_without_price_for_pricing_review(self):
        candidates = PurchaseWorkbenchService._build_split_candidates_from_workbench_rows(
            [
                {
                    'detail_id': 502,
                    'request_id': 9002,
                    'request_no': 'PR9002',
                    'quantity': 2,
                    'ordered_quantity': 0,
                    'remaining_quantity': 2,
                    'weight': 0,
                    'unit_price': None,
                    'supplier_id': None,
                    'supplier_name': None,
                    'mold_id': None,
                    'mold_no': 'M-9002',
                    'material_no': 'GP-20-120',
                    'material_name': 'Guide Pin',
                    'material_mark': None,
                    'material_category': 'hardware_standard',
                    'receive_mode': 'company_warehouse',
                    'receive_site_id': None,
                    'receive_site_name': None,
                    'receive_site_type': None,
                    'receive_address_snapshot': None,
                }
            ]
        )

        self.assertEqual(candidates[0]['split_status'], 'pending_pricing_confirm')
        self.assertTrue(candidates[0]['abnormal_flag'])
        self.assertEqual(candidates[0]['abnormal_reason'], 'hardware_price_missing')

    def test_build_split_groups_separates_hardware_priced_and_unpriced(self):
        candidates = PurchaseWorkbenchService._build_split_candidates_from_workbench_rows(
            [
                {
                    'detail_id': 601,
                    'request_id': 9601,
                    'request_no': 'PR9601',
                    'quantity': 2,
                    'ordered_quantity': 0,
                    'remaining_quantity': 2,
                    'weight': 0,
                    'unit_price': Decimal('12.5'),
                    'supplier_id': 88,
                    'supplier_name': 'Hardware Supplier',
                    'mold_id': None,
                    'mold_no': 'M-9601',
                    'material_no': 'GP-20-120',
                    'material_name': 'Guide Pin',
                    'material_category': 'hardware_standard',
                    'receive_mode': 'company_warehouse',
                },
                {
                    'detail_id': 602,
                    'request_id': 9601,
                    'request_no': 'PR9601',
                    'quantity': 1,
                    'ordered_quantity': 0,
                    'remaining_quantity': 1,
                    'weight': 0,
                    'unit_price': None,
                    'supplier_id': None,
                    'supplier_name': None,
                    'mold_id': None,
                    'mold_no': 'M-9601',
                    'material_no': 'UNKNOWN-HW',
                    'material_name': 'Unknown Hardware',
                    'material_category': 'hardware_standard',
                    'receive_mode': 'company_warehouse',
                },
            ]
        )

        groups = PurchaseWorkbenchService._build_workbench_split_groups(candidates)
        grouped_by_price = {group['price_status']: group for group in groups}

        self.assertEqual(set(grouped_by_price.keys()), {'priced', 'unpriced'})
        self.assertEqual(grouped_by_price['priced']['request_id'], 9601)
        self.assertEqual(grouped_by_price['priced']['request_no'], 'PR9601')
        self.assertEqual(grouped_by_price['unpriced']['request_id'], 9601)
        self.assertEqual(grouped_by_price['unpriced']['request_no'], 'PR9601')
        self.assertEqual(grouped_by_price['priced']['supplier_id'], 88)
        self.assertEqual(grouped_by_price['priced']['total_amount'], 25.0)
        self.assertEqual(grouped_by_price['priced']['suggested_price'], 25.0)
        self.assertIsNone(grouped_by_price['priced']['final_confirmed_price'])
        self.assertEqual(grouped_by_price['priced']['group_status'], 'pending_supplier_confirm')
        self.assertEqual(grouped_by_price['priced']['split_status'], 'pending_supplier_decision')
        self.assertEqual(grouped_by_price['unpriced']['group_status'], 'pending_pricing_confirm')
        self.assertTrue(grouped_by_price['unpriced']['abnormal_flag'])

    def test_pick_lowest_steel_price_row_ignores_specification(self):
        price_rows = [
            SimpleNamespace(id=1, unit_price=Decimal('5.80'), specification='100*200*30'),
            SimpleNamespace(id=2, unit_price=Decimal('5.20'), specification='300*400*50'),
            SimpleNamespace(id=3, unit_price=Decimal('5.50'), specification=None),
        ]

        matched = PurchaseWorkbenchService._pick_lowest_steel_price_row(
            price_rows,
            specification='100*200*30',
        )

        self.assertEqual(matched.id, 2)

    def test_delivery_node_title_uses_execution_wording(self):
        self.assertEqual(PurchaseWorkbenchService.OVERVIEW_NODE_TITLES['delivery'], '发货执行')

    def test_request_status_label_uses_phase1_baseline(self):
        label, status_type = PurchaseWorkbenchService._request_status_label(4)

        self.assertEqual(label, '已取消')
        self.assertEqual(status_type, 'info')

    def test_build_request_node_uses_cancelled_wording_for_closed_requests(self):
        node = PurchaseWorkbenchService._build_request_node(
            [{'request_id': 1, 'request_status': 4}]
        )

        self.assertEqual(node.statusLabel, '已取消')
        self.assertEqual(node.statusType, 'info')

    def test_order_delivery_and_inbound_status_labels_use_phase1_baseline(self):
        order_label, order_type = PurchaseWorkbenchService._order_status_label(4)
        delivery_label, delivery_type = PurchaseWorkbenchService._delivery_status_label('received')
        inbound_label, inbound_type = PurchaseWorkbenchService._inbound_status_label(2)

        self.assertEqual(order_label, '已取消')
        self.assertEqual(order_type, 'info')
        self.assertEqual(delivery_label, '已收货')
        self.assertEqual(delivery_type, 'success')
        self.assertEqual(inbound_label, '已取消')
        self.assertEqual(inbound_type, 'info')

    async def test_list_mold_overview_rows_builds_node_statuses(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'request_status': 2,
                'approval_time': None,
                'expected_date': None,
                'quantity': 8,
                'supplier_id': 9,
                'supplier_name': '供应商A',
                'supplier_confirmed_flag': 1,
                'final_price_source': 'weight',
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_no': 'MAT-1',
                'material_name': '材料1',
            },
            {
                'detail_id': 12,
                'request_id': 101,
                'request_no': 'PR101',
                'request_status': 1,
                'approval_time': None,
                'expected_date': None,
                'quantity': 6,
                'supplier_id': 10,
                'supplier_name': '供应商B',
                'supplier_confirmed_flag': 0,
                'final_price_source': None,
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_no': 'MAT-2',
                'material_name': '材料2',
            },
        ]
        order_rows = [
            {
                'order_id': 200,
                'order_no': 'PO200',
                'status': 1,
                'supplier_confirm_status': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'project_no': 'PJ-01',
                'contract_no': 'CT-01',
                'created_at': None,
                'expected_date': None,
            }
        ]
        delivery_rows = [
            {
                'delivery_id': 300,
                'delivery_no': 'DL300',
                'status': 'shipping',
                'purchase_order_id': 200,
                'purchase_order_no': 'PO200',
                'mold_id': 5,
                'mold_no': 'M-05',
                'created_at': None,
                'delivery_time': None,
                'expected_arrival_time': None,
            }
        ]
        inbound_rows = [
            {
                'inbound_id': 400,
                'inbound_no': 'IN400',
                'status': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'created_at': None,
                'inbound_date': None,
            }
        ]
        exception_rows = [
            {
                'exception_id': 500,
                'purchase_order_no': 'PO200',
                'process_status': 'processing',
                'mold_id': 5,
                'mold_no': 'M-05',
                'created_at': None,
                'material_name': '材料1',
            }
        ]
        mold_rows = [
            {
                'mold_id': 5,
                'mold_no': 'M-05',
                'project_no': 'PJ-01',
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(PurchaseWorkbenchService, '_load_order_overview_rows', AsyncMock(return_value=order_rows)),
            patch.object(PurchaseWorkbenchService, '_load_delivery_overview_rows', AsyncMock(return_value=delivery_rows)),
            patch.object(PurchaseWorkbenchService, '_load_inbound_overview_rows', AsyncMock(return_value=inbound_rows)),
            patch.object(PurchaseWorkbenchService, '_load_exception_overview_rows', AsyncMock(return_value=exception_rows)),
            patch.object(PurchaseWorkbenchService, '_load_mold_overview_rows', AsyncMock(return_value=mold_rows)),
        ):
            rows = await PurchaseWorkbenchService.list_mold_overview_rows_services(db)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].moldNo, 'M-05')
        nodes = {item.code: item for item in rows[0].nodes}
        self.assertEqual(nodes['request'].historyCount, 2)
        self.assertEqual(nodes['order'].statusLabel, '已生成')
        self.assertEqual(nodes['exception'].statusLabel, '异常')

    async def test_get_mold_node_history_returns_order_records(self):
        db = SimpleNamespace()
        with patch.object(
            PurchaseWorkbenchService,
            '_load_order_overview_rows',
            AsyncMock(
                return_value=[
                    {
                        'order_id': 200,
                        'order_no': 'PO200',
                        'status': 1,
                        'supplier_confirm_status': 1,
                        'mold_id': 5,
                        'mold_no': 'M-05',
                        'project_no': 'PJ-01',
                        'contract_no': 'CT-01',
                        'created_at': None,
                        'expected_date': None,
                    }
                ]
            ),
        ):
            history = await PurchaseWorkbenchService.get_mold_node_history_services(db, mold_id=5, node_code='order')

        self.assertEqual(history.moldId, 5)
        self.assertEqual(history.nodeCode, 'order')
        self.assertEqual(history.historyCount, 1)
        self.assertEqual(history.items[0].recordNo, 'PO200')

    async def test_list_split_workbench_rows_groups_ready_details_by_request(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 8,
                'supplier_id': 9,
                'supplier_name': '供应商A',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_name': '材料1',
                'expected_date': None,
            },
            {
                'detail_id': 12,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 6,
                'supplier_id': 10,
                'supplier_name': '供应商B',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_name': '材料2',
                'expected_date': None,
            },
            {
                'detail_id': 13,
                'request_id': 200,
                'request_no': 'PR200',
                'quantity': 4,
                'supplier_id': 8,
                'supplier_name': '供应商C',
                'supplier_confirmed_flag': 0,
                'mold_id': 6,
                'mold_no': 'M-06',
                'material_name': '材料3',
                'expected_date': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.list_group_rows',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(db)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].requestId, 100)
        self.assertEqual(rows[0].pendingDetailCount, 2)
        self.assertEqual(rows[0].quantity, 14.0)
        self.assertEqual(rows[1].requestId, 200)

    async def test_list_split_workbench_rows_excludes_pending_approval_requests(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 10,
                'request_id': 90,
                'request_no': 'PR-PENDING',
                'request_status': 0,
                'expected_date': None,
                'material_no': 'M-PENDING',
                'material_name': 'Pending material',
                'quantity': 5,
                'ordered_quantity': 0,
                'remaining_quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'material_category': 'steel_plate',
                'mold_id': None,
                'mold_no': None,
            },
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR-APPROVED',
                'request_status': 1,
                'expected_date': None,
                'material_no': 'M-APPROVED',
                'material_name': 'Approved material',
                'quantity': 3,
                'ordered_quantity': 0,
                'remaining_quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'material_category': 'steel_plate',
                'mold_id': None,
                'mold_no': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.list_group_rows',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(db)

        self.assertEqual([row.requestId for row in rows], [100])

    async def test_list_split_workbench_rows_hides_grouped_details_after_split_confirm(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 8,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_name': 'Material 1',
                'expected_date': None,
            },
            {
                'detail_id': 12,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': 5,
                'mold_no': 'M-05',
                'material_name': 'Material 2',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.list_grouped_request_detail_ids',
                AsyncMock(return_value={11}),
            ),
        ):
            rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(db)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].requestId, 100)
        self.assertEqual(rows[0].pendingDetailCount, 1)
        self.assertEqual(rows[0].quantity, 3.0)

    async def test_list_split_workbench_rows_accepts_supplier_assigned_details_before_confirmation(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 21,
                'request_id': 300,
                'request_no': 'PR300',
                'quantity': 5,
                'supplier_id': 88,
                'supplier_name': '渚涘簲鍟咥',
                'supplier_confirmed_flag': 0,
                'mold_id': 7,
                'mold_no': 'M-07',
                'material_name': 'Material 7',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=4101,
            material_category='steel_plate',
            material_id=None,
            supplier_id=99,
            supplier_name='Rule Supplier',
            keyword_text='',
            is_exact=0,
            category_name='Steel Plate',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.list_group_rows',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(db)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].requestId, 300)
        self.assertEqual(rows[0].pendingDetailCount, 1)
        self.assertEqual(rows[0].supplierSummary, 'Rule Supplier')

    async def test_list_split_workbench_rows_accepts_approved_details_without_supplier_or_mold_id(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 41,
                'request_id': 410,
                'request_no': 'PR410',
                'quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-410',
                'material_no': 'GL-410',
                'material_name': '模架板',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.list_group_rows',
                AsyncMock(return_value=[]),
            ),
        ):
            rows = await PurchaseWorkbenchService.list_split_workbench_rows_services(db)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].requestId, 410)
        self.assertEqual(rows[0].pendingDetailCount, 1)
        self.assertIsNone(rows[0].supplierSummary)

    async def test_get_split_workbench_detail_keeps_supplier_decision_out_of_split_preview(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 42,
                'request_id': 420,
                'request_no': 'PR420',
                'quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-420',
                'material_no': 'GL-420',
                'material_name': 'P20 Steel Plate',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=3101,
            material_category='steel_plate',
            material_id=None,
            supplier_id=88,
            supplier_name='Supplier A',
            keyword_text='P20',
            is_exact=0,
            category_name='钢板',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 420)

        self.assertEqual(len(result.groups), 1)
        self.assertIsNone(result.groups[0].supplierId)
        self.assertIsNone(result.groups[0].supplierName)
        self.assertEqual(result.groups[0].candidateSupplierSummary, 'Supplier A')
        self.assertEqual(result.groups[0].candidateSuppliers[0].supplierId, 88)
        self.assertEqual(result.groups[0].candidateSuppliers[0].matchRuleId, 3101)
        self.assertEqual(result.groups[0].totalAmount, 0)
        self.assertIsNone(result.pendingDetails[0].candidateSupplierSummary)
        self.assertIsNone(result.pendingDetails[0].unitPrice)
        self.assertEqual(result.pendingDetails[0].totalAmount, 0)

    async def test_get_split_workbench_detail_uses_fallback_other_rule_candidates(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 47,
                'request_id': 470,
                'request_no': 'PR470',
                'quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-470',
                'material_no': 'UB-01',
                'material_name': '上垫板',
                'specification': '50L*150W*85.8T',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=3201,
            material_category='steel_plate',
            material_id=None,
            supplier_id=88,
            supplier_name='Fallback Supplier',
            keyword_text='靠块,折弯块,插刀镶件等剩余其它的',
            is_exact=0,
            category_name='零件',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 470)

        self.assertEqual(result.groups[0].categoryName, '零件')
        self.assertEqual(result.groups[0].candidateSupplierSummary, 'Fallback Supplier')

    async def test_get_split_workbench_detail_does_not_enrich_pricing_or_supplier_candidates(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 61,
                'request_id': 610,
                'request_no': 'PR610',
                'quantity': 3,
                'ordered_quantity': 0,
                'remaining_quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-610',
                'material_no': 'U1-01',
                'material_name': 'Upper plate',
                'specification': '100*100*20',
                'material_mark': '45#',
                'material_category': 'steel_plate',
                'expected_date': None,
                'receive_mode': 'company_warehouse',
                'unit_price': None,
                'total_price': None,
            }
        ]
        rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            material_id=None,
            supplier_id=18,
            supplier_name='Mold Supplier',
            keyword_text='plate,foot,base',
            is_exact=0,
            category_name='Frame',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(PurchaseWorkbenchService, '_enrich_rows_with_split_pricing', AsyncMock()) as enrich_pricing,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 610)

        enrich_pricing.assert_not_awaited()
        self.assertEqual(result.groups[0].categoryName, 'Frame')
        self.assertEqual(result.groups[0].candidateSupplierSummary, 'Mold Supplier')
        self.assertEqual(result.groups[0].totalAmount, 0)
        self.assertIsNone(result.pendingDetails[0].candidateSupplierSummary)
        self.assertIsNone(result.pendingDetails[0].unitPrice)
        self.assertEqual(result.pendingDetails[0].totalAmount, 0)

    async def test_get_split_workbench_detail_prefers_specific_group_over_fallback_rule(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 48,
                'request_id': 480,
                'request_no': 'PR480',
                'quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-480',
                'material_no': 'U1-01',
                'material_name': '上托板',
                'specification': '1400L*1450W*40T',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        mold_rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            material_id=None,
            supplier_id=18,
            supplier_name='Mold Supplier',
            keyword_text='托板,垫脚,模座',
            is_exact=0,
            category_name='模架',
            legacy_category_name=None,
        )
        fallback_rule = SimpleNamespace(
            id=32,
            material_category='steel_plate',
            material_id=None,
            supplier_id=88,
            supplier_name='Fallback Supplier',
            keyword_text='靠块,折弯块,插刀镶件等剩余其它的',
            is_exact=0,
            category_name='零件',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[mold_rule, fallback_rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 480)

        self.assertEqual(result.groups[0].categoryName, '模架')
        self.assertEqual(result.groups[0].candidateSupplierSummary, 'Mold Supplier')

    async def test_get_split_workbench_detail_groups_rows_by_request(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 8,
                'supplier_id': 9,
                'supplier_name': '供应商A',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'MAT-1',
                'material_name': '材料1',
                'specification': '10x10',
                'part_name': '零件1',
                'expected_date': None,
            },
            {
                'detail_id': 12,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 6,
                'supplier_id': 10,
                'supplier_name': '供应商B',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'MAT-2',
                'material_name': '材料2',
                'specification': '12x12',
                'part_name': '零件2',
                'expected_date': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 100)

        self.assertEqual(result.requestId, 100)
        self.assertEqual(len(result.pendingDetails), 2)
        self.assertEqual(len(result.groups), 1)
        self.assertEqual(result.groups[0].detailCount, 2)
        self.assertIsNone(result.groups[0].supplierId)

    async def test_get_split_workbench_detail_rejects_pending_approval_request(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 10,
                'request_id': 90,
                'request_no': 'PR-PENDING',
                'request_status': 0,
                'expected_date': None,
                'material_no': 'M-PENDING',
                'material_name': 'Pending material',
                'quantity': 5,
                'ordered_quantity': 0,
                'remaining_quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'material_category': 'steel_plate',
                'mold_id': None,
                'mold_no': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
        ):
            with self.assertRaises(ValueError):
                await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 90)

    async def test_get_split_workbench_detail_ignores_legacy_supplier_for_grouping(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 31,
                'request_id': 310,
                'request_no': 'PR310',
                'quantity': 3,
                'supplier_id': 66,
                'supplier_name': '渚涘簲鍟咰',
                'supplier_confirmed_flag': 0,
                'mold_id': 8,
                'mold_no': 'M-08',
                'receive_mode': 'company_warehouse',
                'material_no': 'MAT-8',
                'material_name': '鏉愭枡8',
                'specification': '8x8',
                'part_name': '闆朵欢8',
                'expected_date': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 310)

        self.assertEqual(result.requestId, 310)
        self.assertEqual(len(result.pendingDetails), 1)
        self.assertIsNone(result.groups[0].supplierId)
        self.assertIsNone(result.groups[0].supplierName)
        self.assertNotIn('66:8', result.groups[0].groupKey)
        self.assertIn('pc:', result.groups[0].groupKey)

    async def test_get_split_workbench_detail_groups_unsupplied_details_by_category(self):
        db = SimpleNamespace()
        detail_rows = [
            {
                'detail_id': 42,
                'request_id': 420,
                'request_no': 'PR420',
                'quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-420',
                'receive_mode': 'company_warehouse',
                'material_no': 'GL-420',
                'material_name': '模架板',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 420)

        self.assertEqual(result.requestId, 420)
        self.assertEqual(len(result.pendingDetails), 1)
        self.assertEqual(result.groups[0].supplierId, None)
        self.assertEqual(result.groups[0].moldId, None)
        self.assertIn('steel_plate', result.groups[0].groupKey)

    async def test_confirm_split_workbench_persists_rule_match_snapshot_for_unsupplied_detail(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 44,
                'request_id': 440,
                'request_no': 'PR440',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-440',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-440',
                'material_name': '模架板',
                'specification': '20x30',
                'material_mark': 'P20',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=31,
            material_category='steel_plate',
            category_name='模架',
            legacy_category_name='旧模架',
            keyword_text='模架',
            is_exact=0,
            force_split=0,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 1, 'group_no': 'PG20260511002'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=440,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        persisted_group = create_group.await_args.kwargs['group']
        persisted_detail = persisted_group['details'][0]
        self.assertEqual(persisted_group['category_name'], '模架')
        self.assertEqual(persisted_group['match_rule_ids'], [31])
        self.assertEqual(persisted_detail['material_mark'], 'P20')
        self.assertEqual(persisted_detail['match_keyword'], '模架')
        self.assertEqual(persisted_detail['match_rule_id'], 31)
        self.assertIn('模架', persisted_detail['match_reason'])

    async def test_confirm_split_workbench_rejects_pending_approval_request(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 10,
                'request_id': 90,
                'request_no': 'PR-PENDING',
                'request_status': 0,
                'expected_date': None,
                'material_no': 'M-PENDING',
                'material_name': 'Pending material',
                'quantity': 5,
                'ordered_quantity': 0,
                'remaining_quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'material_category': 'steel_plate',
                'mold_id': None,
                'mold_no': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            with self.assertRaises(ValueError):
                await PurchaseWorkbenchService.confirm_split_workbench_services(
                    db,
                    request_id=90,
                    assignments=[],
                    operator_id=1,
                )

        create_group.assert_not_awaited()

    async def test_confirm_split_workbench_rejects_missing_receive_site(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 91,
                'request_id': 910,
                'request_no': 'PR910',
                'request_status': 1,
                'expected_date': None,
                'material_no': 'M-910',
                'material_name': 'Steel Plate',
                'quantity': 5,
                'ordered_quantity': 0,
                'remaining_quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'material_category': 'steel_plate',
                'mold_id': None,
                'mold_no': 'MOLD-910',
                'receive_mode': 'company_warehouse',
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            with self.assertRaisesRegex(ValueError, '请先为所有拆单分组选择收货点'):
                await PurchaseWorkbenchService.confirm_split_workbench_services(
                    db,
                    request_id=910,
                    assignments=[],
                    operator_id=1,
                )

        create_group.assert_not_awaited()

    async def test_confirm_split_workbench_rejects_when_any_group_missing_receive_site(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 91,
                'request_id': 910,
                'request_no': 'PR910',
                'request_status': 1,
                'expected_date': None,
                'material_no': 'M-910-A',
                'material_name': 'Ready Plate',
                'quantity': 5,
                'ordered_quantity': 0,
                'remaining_quantity': 5,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'material_category': 'steel_plate',
                'mold_id': 1,
                'mold_no': 'MOLD-READY',
                'receive_mode': 'company_warehouse',
            },
            {
                'detail_id': 92,
                'request_id': 910,
                'request_no': 'PR910',
                'request_status': 1,
                'expected_date': None,
                'material_no': 'M-910-B',
                'material_name': 'Waiting Plate',
                'quantity': 7,
                'ordered_quantity': 0,
                'remaining_quantity': 7,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'material_category': 'steel_plate',
                'mold_id': 2,
                'mold_no': 'MOLD-WAITING',
                'receive_mode': 'company_warehouse',
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 9, 'group_no': 'PG20260522009'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            with self.assertRaisesRegex(ValueError, '请先为所有拆单分组选择收货点'):
                await PurchaseWorkbenchService.confirm_split_workbench_services(
                    db,
                    request_id=910,
                    assignments=[
                        {
                            'requestDetailId': 91,
                            'targetGroupKey': 'pc:steel_plate:steel_plate:1:company_warehouse',
                            'receiveSiteId': 88,
                            'receiveSiteName': 'Factory warehouse',
                            'receiveSiteType': 'factory',
                            'receiveAddressSnapshot': 'Factory address',
                        },
                        {
                            'requestDetailId': 92,
                            'targetGroupKey': 'pc:steel_plate:steel_plate:2:company_warehouse',
                        },
                    ],
                    operator_id=1,
                )

        create_group.assert_not_awaited()

    async def test_confirm_split_workbench_persists_group_supplier_candidates_before_auto_route(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 45,
                'request_id': 450,
                'request_no': 'PR450',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-450',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-450',
                'material_name': 'Steel Plate',
                'specification': '20x30',
                'material_mark': 'P20',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 5, 'group_no': 'PG20260512001'}),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ) as delete_group_candidates,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(),
            ) as add_group_candidate,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseWorkbenchService._persist_group_supplier_candidates',
                AsyncMock(return_value={5: []}),
            ) as persist_group_candidates,
            patch.object(PurchaseWorkbenchService, '_auto_route_confirmed_split_groups', AsyncMock(return_value=[])) as auto_route_groups,
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=450,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        delete_group_candidates.assert_not_awaited()
        add_group_candidate.assert_not_awaited()
        persist_group_candidates.assert_awaited_once()
        auto_route_groups.assert_awaited_once()

    async def test_confirm_split_workbench_passes_request_id_to_group_supplier_candidate_builder(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 46,
                'request_id': 451,
                'request_no': 'PR451',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-451',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-451',
                'material_name': 'Steel Plate',
                'specification': '20x30',
                'material_mark': 'P20',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        captured_group = {}

        async def build_payloads(_db, *, group, details, operator_id=None):
            captured_group.update(group)
            return [
                {
                    'request_id': int(group['request_id']),
                    'split_group_id': int(group['id']),
                    'partner_id': 920201,
                    'partner_name': 'Supplier A',
                }
            ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 6, 'group_no': 'PG20260512002'}),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id',
                AsyncMock(),
            ) as delete_group_candidates,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
                AsyncMock(),
            ) as add_group_candidate,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(side_effect=build_payloads),
            ) as build_group_candidates,
            patch.object(PurchaseWorkbenchService, '_auto_route_confirmed_split_groups', AsyncMock(return_value=[])) as auto_route_groups,
        ):
            result = await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=451,
                assignments=[],
                operator_id=1,
                operator_name='tester',
                auto_route=False,
            )
        self.assertEqual(captured_group['request_id'], 451)
        self.assertEqual(captured_group['id'], 6)
        build_group_candidates.assert_awaited_once()
        delete_group_candidates.assert_awaited_once_with(db, 6)
        add_group_candidate.assert_awaited_once()

    async def test_confirm_split_workbench_persists_groups_for_decision_flow(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 8,
                'supplier_id': 9,
                'supplier_name': '供应商A',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'MAT-1',
                'material_name': '材料1',
                'specification': '10x10',
                'part_name': '零件1',
                'expected_date': None,
            },
            {
                'detail_id': 12,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 6,
                'supplier_id': 10,
                'supplier_name': '供应商B',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'receive_mode': 'company_warehouse',
                'material_no': 'MAT-2',
                'material_name': '材料2',
                'specification': '12x12',
                'part_name': '零件2',
                'expected_date': None,
            },
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value=SimpleNamespace(id=1, group_no='PG20260429001')),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=100,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.request_id, 100)
        self.assertEqual(result.group_count, 1)
        self.assertEqual(result.groups[0].group_id, 1)
        self.assertEqual(result.groups[0].group_no, 'PG20260429001')
        db.commit.assert_awaited_once()

        self.assertEqual(create_group.await_count, 1)
        persisted_group = create_group.await_args.kwargs['group']
        self.assertEqual({detail['request_detail_id'] for detail in persisted_group['details']}, {11, 12})

    async def test_confirm_split_workbench_accepts_snapshot_groups_after_persist(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 11,
                'request_id': 100,
                'request_no': 'PR100',
                'quantity': 8,
                'supplier_id': 9,
                'supplier_name': '供应商A',
                'supplier_confirmed_flag': 1,
                'mold_id': 5,
                'mold_no': 'M-05',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'MAT-1',
                'material_name': '材料1',
                'specification': '10x10',
                'part_name': '零件1',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 1, 'group_no': 'PG20260430001'}),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=100,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_count, 1)
        self.assertEqual(result.groups[0].group_id, 1)
        self.assertEqual(result.groups[0].group_no, 'PG20260430001')

    async def test_confirm_split_workbench_persists_groups_without_supplier_or_mold_id(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 43,
                'request_id': 430,
                'request_no': 'PR430',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-430',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-430',
                'material_name': '未定商模架板',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 1, 'group_no': 'PG20260511001'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=430,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_count, 1)
        persisted_group = create_group.await_args.kwargs['group']
        self.assertIsNone(persisted_group['supplier_id'])
        self.assertIsNone(persisted_group['mold_id'])
        self.assertEqual(persisted_group['biz_type'], 'steel_plate')
        self.assertEqual(persisted_group['split_status'], 'grouped')
        self.assertFalse(persisted_group['abnormal_flag'])
        self.assertIsNone(persisted_group['abnormal_reason'])

    async def test_confirm_split_workbench_persists_receive_site_selection(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 50,
                'request_id': 500,
                'request_no': 'PR500',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-500',
                'receive_mode': 'direct_to_outsource',
                'material_no': 'GL-500',
                'material_name': 'Steel Plate',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 3, 'group_no': 'PG20260517003'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=500,
                assignments=[
                    {
                        'requestDetailId': 50,
                        'targetGroupKey': 'pc:steel_plate:steel_plate:M-500:direct_to_outsource',
                        'receiveSiteId': 88,
                        'receiveSiteName': '昆山委外点',
                        'receiveSiteType': 'outsource',
                        'receiveAddressSnapshot': '江苏省苏州市昆山市张浦镇',
                    }
                ],
                operator_id=1,
                operator_name='tester',
            )

        persisted_group = create_group.await_args.kwargs['group']
        self.assertEqual(persisted_group['receive_site_id'], 88)
        self.assertEqual(persisted_group['receive_site_name'], '昆山委外点')
        self.assertEqual(persisted_group['receive_site_type'], 'outsource')
        self.assertEqual(persisted_group['receive_address_snapshot'], '江苏省苏州市昆山市张浦镇')

    async def test_confirm_split_workbench_persists_receive_site_without_decision_price_snapshots(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 6201,
                'request_id': 620,
                'request_no': 'PR620',
                'quantity': 2,
                'ordered_quantity': 0,
                'remaining_quantity': 2,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-620',
                'receive_mode': 'company_warehouse',
                'material_no': 'U2-01',
                'material_name': 'Plate',
                'specification': '80*80*20',
                'material_mark': '45#',
                'material_category': 'steel_plate',
                'expected_date': None,
                'unit_price': 5.8,
                'total_price': 23.2,
            }
        ]
        captured_groups = {}
        rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            material_id=None,
            supplier_id=18,
            supplier_name='Supplier A',
            keyword_text='Plate',
            is_exact=0,
            force_split=0,
            category_name='Steel Plate',
            legacy_category_name=None,
        )

        async def capture_create_group(_db, *, request_id, group, operator_id=None):
            captured_groups['request_id'] = request_id
            captured_groups['groups'] = [group]
            return {'id': 1, 'group_no': 'PG20260521001'}

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(side_effect=capture_create_group),
            ),
            patch.object(PurchaseWorkbenchService, '_persist_group_supplier_candidates', AsyncMock()) as persist_candidates,
            patch.object(PurchaseWorkbenchService, '_auto_route_confirmed_split_groups', AsyncMock(return_value=[])) as auto_route_groups,
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=620,
                assignments=[
                    {
                        'requestDetailId': 6201,
                        'targetGroupKey': 'pc:steel_plate:Steel Plate:M-620:company_warehouse',
                        'receiveSiteId': 88,
                        'receiveSiteName': 'KS outsource',
                        'receiveSiteType': 'outsource',
                        'receiveAddressSnapshot': 'KS address',
                    }
                ],
                operator_id=1,
                operator_name='tester',
            )

        persist_candidates.assert_awaited_once()
        auto_route_groups.assert_awaited_once()
        group = captured_groups['groups'][0]
        self.assertEqual(group['receive_site_id'], 88)
        self.assertEqual(group['receive_site_name'], 'KS outsource')
        self.assertEqual(group['total_amount'], 0)
        self.assertEqual(group['split_status'], 'grouped')
        self.assertFalse(group['abnormal_flag'])
        self.assertIsNone(group['abnormal_reason'])
        self.assertIsNone(group['details'][0]['unit_price'])
        self.assertEqual(group['details'][0]['total_price'], 0)

    async def test_confirm_split_workbench_persists_earliest_request_expected_date_as_delivery_date(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 51,
                'request_id': 501,
                'request_no': 'PR501',
                'quantity': 2,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-501',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-501',
                'material_name': 'Steel Plate A',
                'specification': '20x30',
                'material_category': 'steel_plate',
                'expected_date': '2026-05-24 00:00:00',
            },
            {
                'detail_id': 52,
                'request_id': 501,
                'request_no': 'PR501',
                'quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-501',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-502',
                'material_name': 'Steel Plate B',
                'specification': '25x35',
                'material_category': 'steel_plate',
                'expected_date': '2026-05-22 00:00:00',
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 4, 'group_no': 'PG20260517004'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=501,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        persisted_group = create_group.await_args.kwargs['group']
        self.assertEqual(persisted_group['request_expected_dates'], ['2026-05-22 00:00:00', '2026-05-24 00:00:00'])
        self.assertEqual(persisted_group['delivery_date'], '2026-05-22 00:00:00')

    async def test_confirm_split_workbench_does_not_mark_price_exception_when_steel_row_has_no_price(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 46,
                'request_id': 460,
                'request_no': 'PR460',
                'quantity': 4,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': 8,
                'mold_no': 'M-08',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'GL-460',
                'material_name': 'Steel Plate',
                'specification': '20x30',
                'material_mark': 'NAK80',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=3102,
            material_category='steel_plate',
            material_id=None,
            supplier_id=88,
            supplier_name='Supplier A',
            keyword_text='Steel',
            is_exact=0,
            category_name='Steel Plate',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 2, 'group_no': 'PG20260512002'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=460,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        persisted_group = create_group.await_args.kwargs['group']
        self.assertEqual(persisted_group['split_status'], 'grouped')
        self.assertFalse(persisted_group['abnormal_flag'])
        self.assertIsNone(persisted_group['abnormal_reason'])
        self.assertEqual(persisted_group['candidate_supplier_summary'], 'Supplier A')

    async def test_enrich_rows_with_split_pricing_applies_hardware_price_snapshot(self):
        db = SimpleNamespace(execute=AsyncMock())
        hardware_price = SimpleNamespace(
            id=901,
            material_no='GP-20-120',
            material_name='Guide Pin',
            specification='20x120',
            brand='MISUMI',
            unit_price=Decimal('12.5'),
            supplier_id=920208,
            supplier_name='MISUMI Supplier',
        )
        db.execute.return_value = _FakeScalarResult([hardware_price])
        rows = [
            {
                'detail_id': 47,
                'request_id': 470,
                'request_no': 'PR470',
                'quantity': 2,
                'ordered_quantity': 0,
                'remaining_quantity': 2,
                'supplier_id': None,
                'supplier_name': None,
                'mold_id': 8,
                'mold_no': 'M-08',
                'material_no': 'GP-20-120',
                'material_name': 'Guide Pin',
                'specification': '20x120',
                'brand': 'MISUMI',
                'material_category': 'hardware_standard',
                'unit_price': None,
            }
        ]

        enriched_rows = await PurchaseWorkbenchService._enrich_rows_with_split_pricing(db, rows)

        self.assertEqual(enriched_rows[0]['unit_price'], 12.5)
        self.assertEqual(enriched_rows[0]['total_price'], 25.0)
        self.assertEqual(enriched_rows[0]['final_price_source'], 'hardware_price:901')
        self.assertEqual(enriched_rows[0]['supplier_id'], 920208)

    async def test_confirm_split_workbench_marks_hardware_missing_price_for_pricing_review(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 48,
                'request_id': 480,
                'request_no': 'PR480',
                'quantity': 1,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': 8,
                'mold_no': 'M-08',
                'receive_mode': 'company_warehouse',
                'receive_site_id': 88,
                'material_no': 'UNKNOWN-HW',
                'material_name': 'Unknown Hardware',
                'specification': 'M8',
                'brand': None,
                'material_category': 'hardware_standard',
                'expected_date': None,
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(
                PurchaseWorkbenchService,
                '_load_active_hardware_price_rows',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.create_group',
                AsyncMock(return_value={'id': 6, 'group_no': 'PG20260512006'}),
            ) as create_group,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads',
                AsyncMock(return_value=[]),
            ),
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=480,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        persisted_group = create_group.await_args.kwargs['group']
        self.assertEqual(persisted_group['split_status'], 'pending_pricing_confirm')
        self.assertTrue(persisted_group['abnormal_flag'])
        self.assertEqual(persisted_group['abnormal_reason'], 'hardware_price_missing')

    async def test_workbench_arrival_items_point_to_arrival_confirm_page(self):
        db = SimpleNamespace()
        arrival_rows = [
            {
                'delivery_id': 300,
                'delivery_no': 'DL300',
                'purchase_order_no': 'PO200',
                'partner_name': '供应商A',
                'delivery_qty': 10,
                'received_qty': 0,
                'return_qty': 0,
                'expected_arrival_time': None,
                'status': 'shipping',
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(PurchaseWorkbenchService, '_load_arrival_rows', AsyncMock(return_value=arrival_rows)),
            patch.object(PurchaseWorkbenchService, '_load_exception_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_design_change_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_delivery_change_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_supplement_request_rows', AsyncMock(return_value=[])),
        ):
            summary = await PurchaseWorkbenchService.get_summary_services(db)

        self.assertEqual(summary.arrivalItems[0].path, '/purchase/arrival-confirm')

    async def test_workbench_summary_exposes_phase4_enhancement_items(self):
        db = SimpleNamespace()
        design_change_rows = [
            {
                'change_id': 701,
                'change_no': 'EC202605090001',
                'change_name': '新增导柱补采',
                'status': 4,
                'mold_id': 5,
                'mold_no': 'M-05',
                'created_at': None,
            }
        ]
        delivery_change_rows = [
            {
                'change_id': 801,
                'change_no': 'DC202605090001',
                'change_type': 'supplement',
                'status': 'processing',
                'target_type': 'mold',
                'target_no': 'M-05',
                'target_name': 'M-05 模具',
                'created_at': None,
            }
        ]
        supplement_request_rows = [
            {
                'request_id': 901,
                'request_no': 'PR202605090001',
                'request_type': 2,
                'source_type': 'hardware:change_submit',
                'change_reason_type': 'PROCESS_ABNORMAL',
                'change_reason_text': '追加采购导柱',
                'mold_id': 5,
                'mold_no': 'M-05',
                'created_at': None,
            }
        ]
        exception_rows = [
            {
                'exception_id': 601,
                'purchase_order_no': 'PO202605090001',
                'partner_name': '渚涘簲鍟咥',
                'material_name': '异常退回物料',
                'exception_qty': 2,
                'exception_type': 'quantity_mismatch',
                'process_status': 'processing',
            }
        ]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(PurchaseWorkbenchService, '_load_arrival_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_exception_rows', AsyncMock(return_value=exception_rows)),
            patch.object(PurchaseWorkbenchService, '_load_design_change_rows', AsyncMock(return_value=design_change_rows)),
            patch.object(PurchaseWorkbenchService, '_load_delivery_change_rows', AsyncMock(return_value=delivery_change_rows)),
            patch.object(PurchaseWorkbenchService, '_load_supplement_request_rows', AsyncMock(return_value=supplement_request_rows)),
        ):
            summary = await PurchaseWorkbenchService.get_summary_services(db)

        metric_map = {item.code: item for item in summary.metrics}
        self.assertEqual(metric_map['open_enhancement'].count, 4)
        self.assertEqual(len(summary.enhancementItems), 4)
        self.assertEqual(summary.enhancementItems[0].id, 'design-change-701')
        self.assertEqual(summary.enhancementItems[0].path, '/designChange/apply')
        self.assertEqual(summary.enhancementItems[1].id, 'delivery-change-801')
        self.assertEqual(summary.enhancementItems[1].path, '/system/deliveryChange')
        self.assertEqual(summary.enhancementItems[2].id, 'supplement-request-901')
        self.assertEqual(summary.enhancementItems[2].path, '/purchase/request')
        self.assertEqual(summary.enhancementItems[3].id, 'exception-601')
        self.assertEqual(summary.enhancementItems[3].path, '/purchase/supplierDeliveryException')
        self.assertEqual(summary.enhancementItems[3].query['focus'], 'exception')

    async def test_delivery_history_uses_shipment_wording(self):
        db = SimpleNamespace()
        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch.object(PurchaseWorkbenchService, '_load_order_overview_rows', AsyncMock(return_value=[])),
            patch.object(
                PurchaseWorkbenchService,
                '_load_delivery_overview_rows',
                AsyncMock(
                    return_value=[
                        {
                            'delivery_id': 300,
                            'delivery_no': 'DL300',
                            'status': 'shipping',
                            'purchase_order_id': 200,
                            'purchase_order_no': 'PO200',
                            'mold_id': 5,
                            'mold_no': 'M-05',
                            'created_at': None,
                            'delivery_time': None,
                            'expected_arrival_time': None,
                        }
                    ]
                ),
            ),
            patch.object(PurchaseWorkbenchService, '_load_inbound_overview_rows', AsyncMock(return_value=[])),
            patch.object(PurchaseWorkbenchService, '_load_exception_overview_rows', AsyncMock(return_value=[])),
        ):
            history = await PurchaseWorkbenchService.get_mold_node_history_services(db, mold_id=5, node_code='delivery')

        self.assertEqual(history.items[0].statusLabel, '发货中')


if __name__ == '__main__':
    unittest.main()
