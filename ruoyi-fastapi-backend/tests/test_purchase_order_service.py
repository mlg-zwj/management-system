import sys
import types
import unittest
import asyncio
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.exc import IntegrityError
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

from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel, PurchaseOrderSplitRequestModel
from module_admin.service.purchase_order_bom_sync_service import PurchaseOrderBomSyncService
from module_admin.service.purchase_order_create_service import PurchaseOrderCreateService
from module_admin.service.purchase_order_execution_metrics_query_service import PurchaseOrderExecutionMetricsQueryService
from module_admin.service.purchase_order_read_facade_service import PurchaseOrderReadFacadeService
from module_admin.service.purchase_order_service import PurchaseOrderService


class PurchaseOrderServiceTestCase(unittest.TestCase):
    def test_order_create_total_amount_uses_detail_subtotals(self):
        total = PurchaseOrderCreateService._calculate_order_total_amount(
            [
                PurchaseOrderDetailModel(quantity=2, unit_price=8, total_price=16),
                PurchaseOrderDetailModel(quantity=6, unit_price=8, total_price=0),
            ]
        )

        self.assertEqual(total, 64)

    def test_order_create_core_overwrites_header_total_from_details(self):
        class FakeOrderService:
            captured_total = None

            @staticmethod
            async def _fill_partner_snapshot(_db, _purchase_order):
                return None

            @staticmethod
            async def _fill_receive_party_snapshot(_db, _purchase_order):
                return None

            @staticmethod
            def _has_request_detail_binding(_purchase_order):
                return False

            @staticmethod
            async def _fill_request_snapshot(_db, _purchase_order):
                return None

            @staticmethod
            async def _prepare_order_details(_db, _purchase_order):
                return [], []

            @staticmethod
            async def _sync_request_order_relation_snapshot(_db, _purchase_order):
                return None

            @staticmethod
            async def _add_purchase_order_with_order_no_retry(_db, purchase_order, **_kwargs):
                FakeOrderService.captured_total = purchase_order.total_amount
                return SimpleNamespace(id=7, order_no=purchase_order.order_no)

            @staticmethod
            async def _sync_bom_purchase_state(_db, _bom_ids):
                return None

        module = sys.modules[FakeOrderService.__module__]
        old_detail_dao = getattr(module, 'PurchaseOrderDetailDao', None)
        old_detail_service = getattr(module, 'PurchaseRequestDetailService', None)
        module.PurchaseOrderDetailDao = SimpleNamespace(add_purchase_order_detail_dao=AsyncMock())
        module.PurchaseRequestDetailService = SimpleNamespace(sync_tracking_for_request_details=AsyncMock())
        try:
            asyncio.run(
                PurchaseOrderCreateService.create_purchase_order_core(
                    SimpleNamespace(),
                    PurchaseOrderModel(
                        order_no='PO-TOTAL-001',
                        request_id=1,
                        total_amount=999,
                        detail_list=[
                            PurchaseOrderDetailModel(quantity=2, unit_price=8, total_price=16),
                            PurchaseOrderDetailModel(quantity=6, unit_price=8, total_price=48),
                        ],
                    ),
                    order_service=FakeOrderService,
                )
            )
        finally:
            if old_detail_dao is None:
                delattr(module, 'PurchaseOrderDetailDao')
            else:
                module.PurchaseOrderDetailDao = old_detail_dao
            if old_detail_service is None:
                delattr(module, 'PurchaseRequestDetailService')
            else:
                module.PurchaseRequestDetailService = old_detail_service

        self.assertEqual(FakeOrderService.captured_total, 64)

    def test_execution_snapshot_logic_is_owned_by_snapshot_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        snapshot_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_execution_snapshot_service.py'
        ).read_text(encoding='utf-8')
        metrics_query_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_execution_metrics_query_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderExecutionSnapshotService._build_order_execution_fields',
            'PurchaseOrderExecutionSnapshotService._fill_detail_inbound_metrics',
            'PurchaseOrderExecutionSnapshotService._load_order_execution_snapshot_map',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderExecutionSnapshotService:',
            'async def _fill_detail_inbound_metrics',
            'async def _load_order_execution_snapshot_map',
            'async def _enrich_order_execution_rows',
            'PurchaseOrderExecutionMetricsQueryService.load_order_execution_snapshot_map',
            'SupplierProcessConfirmDao.get_latest_by_sources',
        ]:
            self.assertIn(marker, snapshot_service)

        for marker in [
            'class PurchaseOrderExecutionMetricsQueryService:',
            'async def load_order_execution_snapshot_map',
            "PurchaseOrderDetail.order_id.label('order_id')",
            "PurchaseSupplierDeliveryDetail.purchase_order_id.label('order_id')",
            "PurchaseDirectDelivery.purchase_order_id.label('order_id')",
            "MaterialInboundDetail.order_id.label('order_id')",
        ]:
            self.assertNotIn(marker, order_service)
            self.assertNotIn(marker, snapshot_service)
            self.assertIn(marker, metrics_query_service)

        self.assertIn('async def sync_order_execution_snapshot_services', order_service)
        self.assertIn("PurchaseOrderDao.edit_purchase_order_dao(db, {'id': order_id, 'status': order_status})", order_service)
        self.assertNotIn('async def sync_order_execution_snapshot_services', snapshot_service)

    def test_split_preview_logic_is_owned_by_split_preview_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        split_preview_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_split_preview_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderSplitPreviewService._collect_split_candidates',
            'PurchaseOrderSplitPreviewService._build_purchase_order_groups',
            'PurchaseOrderSplitPreviewService.preview_split_purchase_orders_services',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderSplitPreviewService:',
            'async def _collect_split_candidates',
            'def _build_split_groups',
            'async def preview_split_purchase_orders_services',
        ]:
            self.assertIn(marker, split_preview_service)

        for marker in [
            'ordered_map = {int(row[0]): float(row[1] or 0)',
            "'不拆单模式要求所有采购明细属于同一个供应商，请改用自动拆单'",
            'PurchaseOrderSplitPreviewResultModel(',
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, split_preview_service)

        self.assertIn('async def create_purchase_orders_from_split_services', order_service)
        self.assertNotIn('async def create_purchase_orders_from_split_services', split_preview_service)

    def test_order_number_logic_is_owned_by_number_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        number_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_number_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderNumberService.add_purchase_order_with_order_no_retry',
            'PurchaseOrderNumberService.generate_order_no',
            'PurchaseOrderNumberService.lock_order_no_generation',
            'PurchaseOrderNumberService.db_dialect_name',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderNumberService:',
            'async def add_purchase_order_with_order_no_retry',
            'async def generate_order_no',
            'async def lock_order_no_generation',
            'def is_order_no_unique_violation',
            'def increment_order_no',
            'def db_dialect_name',
        ]:
            self.assertIn(marker, number_service)

        for marker in [
            'uk_purchase_order_no',
            'db.begin_nested()',
            "func.pg_advisory_xact_lock(func.hashtext(f'purchase_order:{prefix}'))",
            "return f'{prefix}{seq:04d}'",
            "return f'{prefix}{sequence + 1:0{width}d}'",
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, number_service)

    def test_order_create_logic_is_owned_by_create_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        create_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_create_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderCreateService.create_purchase_order_core',
            'PurchaseOrderCreateService.create_purchase_orders_from_workbench_groups_services',
            'PurchaseOrderCreateService.create_purchase_orders_from_split_services',
            'PurchaseOrderCreateService.add_purchase_order_services',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderCreateService:',
            'async def create_purchase_order_core',
            'async def create_purchase_orders_from_workbench_groups_services',
            'async def create_purchase_orders_from_split_services',
            'async def add_purchase_order_services',
            'created_orders: list[PurchaseOrderBatchCreateItemModel]',
            'await service._create_purchase_order_core',
        ]:
            self.assertIn(marker, create_service)

        for marker in [
            'created_orders: list[PurchaseOrderBatchCreateItemModel]',
            'PurchaseOrderBatchCreateItemModel(',
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, create_service)

    def test_order_mutation_logic_is_owned_by_mutation_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        mutation_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_mutation_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderMutationService.validate_detail_rebuild_allowed',
            'PurchaseOrderMutationService.validate_order_delete_allowed',
            'PurchaseOrderMutationService.edit_purchase_order_services',
            'PurchaseOrderMutationService.delete_purchase_order_services',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderMutationService:',
            'async def validate_detail_rebuild_allowed',
            'async def validate_order_delete_allowed',
            'async def edit_purchase_order_services',
            'async def delete_purchase_order_services',
            "'当前采购订单已被供应商发货单引用，不能重建明细'",
            "'采购订单已生成直送委外记录，不能删除'",
        ]:
            self.assertIn(marker, mutation_service)

        for marker in [
            "select(func.count())",
            "'当前采购订单已被供应商发货单引用，不能重建明细'",
            "'采购订单已生成直送委外记录，不能删除'",
            "PurchaseOrderDao.delete_purchase_order_dao(db, order_ids)",
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, mutation_service)

    def test_order_prepare_logic_is_owned_by_prepare_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        prepare_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_prepare_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseOrderPrepareService.fill_partner_snapshot',
            'PurchaseOrderPrepareService.fill_receive_party_snapshot',
            'PurchaseOrderPrepareService.validate_direct_order_relation',
            'PurchaseOrderPrepareService.sync_request_order_relation_snapshot',
            'PurchaseOrderPrepareService.prepare_order_details',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'class PurchaseOrderPrepareService:',
            'async def fill_partner_snapshot',
            'async def fill_receive_party_snapshot',
            'async def validate_direct_order_relation',
            'async def sync_request_order_relation_snapshot',
            'async def prepare_order_details',
            'PartnerDao',
            'PurchaseRequestDetailDao',
            'ContractDao',
            'MoldDao',
            'ProjectDao',
            'MaterialDao',
        ]:
            self.assertIn(marker, prepare_service)

        for marker in [
            "raise ValueError('直接下单时必须选择合同')",
            "raise ValueError('采购订单明细数量不能超过申请明细的剩余可下单数量')",
            "detail.material_no = detail.material_no or material.material_no",
            "purchase_order.receive_party_type = 'outsourcer'",
            "purchase_order.request_no = request_no_by_id.get(int(purchase_order.request_id))",
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, prepare_service)

    def test_bom_purchase_state_logic_is_owned_by_bom_sync_service(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        bom_sync_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_bom_sync_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseOrderBomSyncService.sync_bom_purchase_state', order_service)
        self.assertIn('class PurchaseOrderBomSyncService:', bom_sync_service)
        self.assertIn('async def sync_bom_purchase_state', bom_sync_service)

        for marker in [
            'BomDao.get_bom_by_id',
            'PurchaseRequestDetail.quantity',
            'PurchaseOrderDetail.quantity',
            'MaterialInboundDetail.qualified_quantity',
            'PurchaseDirectDelivery.company_confirmed_qty',
            'bom.is_purchased =',
            'bom.purchase_id =',
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, bom_sync_service)

    def test_order_read_facade_owns_list_and_detail_queries(self):
        order_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_service.py'
        ).read_text(encoding='utf-8')
        read_facade_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_order_read_facade_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class PurchaseOrderReadFacadeService:',
            'async def get_purchase_order_list_services',
            'async def get_purchase_order_detail_services',
            'async def get_purchase_order_detail_list_services',
            'PurchaseOrderDao.get_purchase_order_list',
            'PurchaseOrderDao.get_purchase_order_by_id',
            'PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id',
        ]:
            self.assertIn(marker, read_facade_service)

        for marker in [
            'PurchaseOrderReadFacadeService.get_purchase_order_list_services',
            'PurchaseOrderReadFacadeService.get_purchase_order_detail_services',
            'PurchaseOrderReadFacadeService.get_purchase_order_detail_list_services',
        ]:
            self.assertIn(marker, order_service)

        for marker in [
            'PurchaseOrderDao.get_purchase_order_list',
            "purchase_order['detail_list']",
        ]:
            self.assertNotIn(marker, order_service)
            self.assertIn(marker, read_facade_service)

    def test_build_purchase_order_groups_supports_auto_and_no_split_modes(self):
        candidates = [
            {
                'request_detail_id': 2,
                'request_id': 9,
                'request_no': 'PR-9',
                'supplier_id': 20,
                'supplier_name': 'B',
                'mold_id': 100,
                'mold_no': 'M-100',
                'receive_mode': 'company_warehouse',
                'remaining_quantity': 1.25,
                'total_price': 12.5,
            },
            {
                'request_detail_id': 1,
                'request_id': 9,
                'request_no': 'PR-9',
                'supplier_id': 20,
                'supplier_name': 'B',
                'mold_id': 100,
                'mold_no': 'M-100',
                'receive_mode': 'company_warehouse',
                'remaining_quantity': 2,
                'total_price': 20,
            },
            {
                'request_detail_id': 3,
                'request_id': 10,
                'request_no': 'PR-10',
                'supplier_id': 21,
                'supplier_name': 'A',
                'mold_id': 101,
                'mold_no': 'M-101',
                'receive_mode': 'company_warehouse',
                'remaining_quantity': 3,
                'total_price': 30,
            },
        ]

        groups = PurchaseOrderService._build_purchase_order_groups(
            candidates,
            PurchaseOrderSplitRequestModel(split_mode='auto_split'),
        )

        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0]['supplier_name'], 'A')
        self.assertEqual(groups[1]['detail_count'], 2)
        self.assertEqual(groups[1]['total_quantity'], 3.25)
        self.assertEqual([item['request_detail_id'] for item in groups[1]['details']], [1, 2])

        with self.assertRaisesRegex(ValueError, '同一个供应商'):
            PurchaseOrderService._build_purchase_order_groups(
                candidates,
                PurchaseOrderSplitRequestModel(split_mode='no_split'),
            )

    def test_build_order_execution_fields_uses_stage3_quantity_chain(self):
        row = {'status': 1, 'supplier_confirm_status': 1, 'receive_mode': 'company_warehouse'}
        metrics = {'ordered_quantity': 10, 'delivery_quantity': 8, 'arrival_confirmed_quantity': 5, 'inbound_quantity': 2}

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'receiving_inspection')
        self.assertEqual(result['orderedQuantity'], 10)
        self.assertEqual(result['pendingDeliveryQuantity'], 2)
        self.assertEqual(result['pendingArrivalQuantity'], 3)
        self.assertEqual(result['pendingInboundQuantity'], 3)

    def test_build_order_execution_fields_marks_finished_after_full_inbound(self):
        row = {'status': 3, 'supplier_confirm_status': 1, 'receive_mode': 'company_warehouse'}
        metrics = {'ordered_quantity': 10, 'delivery_quantity': 10, 'arrival_confirmed_quantity': 10, 'inbound_quantity': 10}

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'finish_inbound')
        self.assertEqual(result['executionProgressPercent'], 100)

    def test_build_order_execution_fields_waits_for_supplier_acceptance_before_follow_up(self):
        row = {'status': 1, 'supplier_confirm_status': 0, 'receive_mode': 'company_warehouse'}
        metrics = {'ordered_quantity': 10, 'delivery_quantity': 0, 'arrival_confirmed_quantity': 0, 'inbound_quantity': 0}

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'place_order')

    def test_build_reject_transfer_fields_marks_only_open_tasks_actionable(self):
        pending = PurchaseOrderService._build_reject_transfer_fields(
            {'id': 55, 'supplier_confirm_status': 2},
            {'status': 'pending_transfer', 'task_id': 1},
        )
        ordered = PurchaseOrderService._build_reject_transfer_fields(
            {'id': 55, 'supplier_confirm_status': 2},
            {'status': 'ordered', 'task_id': 1, 'target_order_id': 56, 'target_order_no': 'PO202605200001'},
        )

        self.assertTrue(pending['hasOpenRejectTransferTask'])
        self.assertFalse(ordered['hasOpenRejectTransferTask'])
        self.assertEqual(ordered['rejectTransferTargetOrderNo'], 'PO202605200001')

    def test_build_reject_transfer_fields_accepts_camel_case_rows(self):
        pending = PurchaseOrderService._build_reject_transfer_fields(
            {'id': 57, 'supplierConfirmStatus': 2},
            {'status': 'pending_transfer', 'task_id': 2},
        )

        self.assertEqual(pending['rejectTransferTaskId'], 2)
        self.assertTrue(pending['hasOpenRejectTransferTask'])

    def test_build_order_execution_fields_accepts_camel_case_rows(self):
        row = {'status': 1, 'supplierConfirmStatus': 1, 'receiveMode': 'company_warehouse'}
        metrics = {'ordered_quantity': 10, 'delivery_quantity': 0, 'arrival_confirmed_quantity': 0, 'inbound_quantity': 0}

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['currentStageCode'], 'follow_up')

    def test_build_order_execution_fields_uses_delivery_plan_metrics_when_present(self):
        row = {'status': 2, 'supplier_confirm_status': 1, 'receive_mode': 'company_warehouse'}
        metrics = {
            'ordered_quantity': 10,
            'delivery_quantity': 0,
            'arrival_confirmed_quantity': 0,
            'inbound_quantity': 0,
            'delivery_plan_quantity': 10,
            'delivery_plan_shipped_quantity': 3,
            'delivery_plan_outsource_quantity': 7,
        }

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['deliveryPlanQuantity'], 10)
        self.assertEqual(result['deliveryPlanShippedQuantity'], 3)
        self.assertEqual(result['deliveryPlanOutsourceQuantity'], 7)

    def test_build_delivery_risk_fields_marks_due_soon_and_overdue(self):
        due_soon = PurchaseOrderService._build_delivery_risk_fields(
            {'latest_expected_date': datetime(2026, 6, 25, 18, 0)},
            'follow_up',
            today=date(2026, 6, 23),
        )
        overdue = PurchaseOrderService._build_delivery_risk_fields(
            {'expectedDate': '2026-06-20T09:00:00'},
            'follow_up',
            today=date(2026, 6, 23),
        )

        self.assertEqual(due_soon['remainingDays'], 2)
        self.assertEqual(due_soon['deliveryRiskStatus'], 'due_soon')
        self.assertEqual(overdue['remainingDays'], -3)
        self.assertEqual(overdue['deliveryRiskStatus'], 'overdue')


class PurchaseOrderServiceAsyncTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_main_facade_delegates_order_list_to_read_facade_with_stable_order_service(self):
        db = SimpleNamespace()
        query = SimpleNamespace()

        with patch.object(
            PurchaseOrderReadFacadeService,
            'get_purchase_order_list_services',
            AsyncMock(return_value=['ok']),
        ) as get_order_list:
            result = await PurchaseOrderService.get_purchase_order_list_services(db, query, is_page=True)

        self.assertEqual(result, ['ok'])
        get_order_list.assert_awaited_once()
        self.assertEqual(get_order_list.await_args.args, (db, query, True))
        self.assertIs(get_order_list.await_args.kwargs['order_service'], PurchaseOrderService)

    async def test_main_facade_delegates_bom_purchase_state_to_bom_sync_service(self):
        db = SimpleNamespace()
        bom_ids = {3, 5}

        with patch.object(
            PurchaseOrderBomSyncService,
            'sync_bom_purchase_state',
            AsyncMock(),
        ) as sync_bom_purchase_state:
            await PurchaseOrderService._sync_bom_purchase_state(db, bom_ids)

        sync_bom_purchase_state.assert_awaited_once_with(db, bom_ids)

    async def test_order_execution_metrics_query_returns_empty_without_querying_for_empty_ids(self):
        db = SimpleNamespace(execute=AsyncMock())

        result = await PurchaseOrderExecutionMetricsQueryService.load_order_execution_snapshot_map(db, [None])

        self.assertEqual(result, {})
        db.execute.assert_not_awaited()

    async def test_sync_order_execution_snapshot_updates_persisted_status(self):
        db = SimpleNamespace()

        with (
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderService._load_order_execution_snapshot_map',
                AsyncMock(
                    return_value={
                        42: {
                            'ordered_quantity': 10,
                            'delivery_quantity': 6,
                            'arrival_confirmed_quantity': 0,
                            'inbound_quantity': 0,
                        }
                    }
                ),
            ),
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value={'id': 42, 'status': 2, 'supplier_confirm_status': 1}),
            ),
            patch(
                'module_admin.service.purchase_order_service.PurchaseOrderDao.edit_purchase_order_dao',
                AsyncMock(),
            ) as edit_order,
        ):
            result = await PurchaseOrderService.sync_order_execution_snapshot_services(db, [42, 42])

        self.assertEqual(result[42]['delivery_quantity'], 6)
        edit_order.assert_awaited_once_with(db, {'id': 42, 'status': 1})
    async def test_generate_order_no_locks_postgresql_daily_prefix_before_incrementing(self):
        class _FakeResult:
            def __init__(self, value=None):
                self._value = value

            def scalar(self):
                return self._value

        today = datetime.now().strftime('%Y%m%d')
        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[_FakeResult(), _FakeResult(f'PO{today}0003')]),
            get_bind=lambda: SimpleNamespace(dialect=SimpleNamespace(name='postgresql')),
        )

        order_no = await PurchaseOrderService.generate_order_no(db)

        self.assertEqual(order_no, f'PO{today}0004')
        self.assertEqual(db.execute.await_count, 2)
        self.assertIn('pg_advisory_xact_lock', str(db.execute.await_args_list[0].args[0]))

    async def test_add_purchase_order_retries_generated_order_no_after_unique_violation(self):
        class _FakeSavepoint:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        db = SimpleNamespace(begin_nested=lambda: _FakeSavepoint())
        purchase_order = PurchaseOrderModel(order_no='PO202606120003', partner_id=920207)
        duplicate_error = IntegrityError(
            'INSERT INTO purchase_order ...',
            {'order_no': 'PO202606120003'},
            Exception('duplicate key value violates unique constraint "uk_purchase_order_no"'),
        )

        with patch(
            'module_admin.service.purchase_order_service.PurchaseOrderDao.add_purchase_order_dao',
            AsyncMock(side_effect=[duplicate_error, SimpleNamespace(id=8, order_no='PO202606120004')]),
        ) as add_purchase_order, patch.object(
            PurchaseOrderService,
            'generate_order_no',
            AsyncMock(return_value='PO202606120004'),
        ) as generate_order_no:
            result = await PurchaseOrderService._add_purchase_order_with_order_no_retry(
                db,
                purchase_order,
                allow_order_no_retry=True,
            )

        self.assertEqual(result.order_no, 'PO202606120004')
        self.assertEqual(purchase_order.order_no, 'PO202606120004')
        self.assertEqual(add_purchase_order.await_count, 2)
        generate_order_no.assert_awaited_once()

    async def test_fill_detail_metrics_exposes_per_detail_delivery_chain(self):
        class _FakeMappings:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

        class _FakeResult:
            def __init__(self, rows):
                self._rows = rows

            def mappings(self):
                return _FakeMappings(self._rows)

        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _FakeResult([{'order_detail_id': 101, 'received_quantity': 2, 'occupied_quantity': 2}]),
                    _FakeResult([]),
                    _FakeResult(
                        [
                            {
                                'order_detail_id': 101,
                                'delivery_quantity': 8,
                                'arrival_confirmed_quantity': 5,
                                'return_quantity': 1,
                            }
                        ]
                    ),
                    _FakeResult([]),
                ]
            )
        )
        detail = SimpleNamespace(
            id=101,
            order_id=10,
            order_no='PO-10',
            request_detail_id=None,
            bom_id=None,
            material_id=1,
            material_no='B2-02',
            material_name='下垫脚',
            specification='1650L*261W*101T',
            unit='件',
            quantity=10,
            unit_price=5.9,
            total_price=59,
            mold_id=None,
            mold_no=None,
            part_id=None,
            part_no=None,
            part_name=None,
            inbound_quantity=0,
            status=1,
            supplier_progress_percent=0,
            supplier_est_finish_time=None,
            latest_expected_date=None,
            delay_flag=0,
            delay_reason=None,
            design_change_impact_flag=0,
            design_change_impact_note=None,
            remark=None,
            created_at=None,
            updated_at=None,
        )

        result = await PurchaseOrderService._fill_detail_inbound_metrics(db, [detail])

        self.assertEqual(result[0].supplier_delivery_quantity, 7)
        self.assertEqual(result[0].arrival_confirmed_quantity, 5)
        self.assertEqual(result[0].supplier_return_quantity, 1)
        self.assertEqual(result[0].supply_remaining_quantity, 3)
        self.assertEqual(result[0].inbound_quantity, 2)

    async def test_order_execution_snapshot_uses_delivery_detail_order_for_mixed_delivery(self):
        class _FakeMappings:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

        class _FakeResult:
            def __init__(self, rows):
                self._rows = rows

            def mappings(self):
                return _FakeMappings(self._rows)

        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _FakeResult(
                        [
                            {'order_id': 68, 'ordered_quantity': 18},
                            {'order_id': 67, 'ordered_quantity': 37},
                        ]
                    ),
                    _FakeResult(
                        [
                            {'order_id': 68, 'delivery_quantity': 18, 'arrival_confirmed_quantity': 9},
                            {'order_id': 67, 'delivery_quantity': 37, 'arrival_confirmed_quantity': 0},
                        ]
                    ),
                    _FakeResult([]),
                    _FakeResult(
                        [
                            {'order_id': 68, 'inbound_quantity': 9},
                            {'order_id': 67, 'inbound_quantity': 0},
                        ]
                    ),
                ]
            )
        )

        result = await PurchaseOrderService._load_order_execution_snapshot_map(db, [68, 67])

        self.assertEqual(result[68]['delivery_quantity'], 18)
        self.assertEqual(result[68]['arrival_confirmed_quantity'], 9)
        self.assertEqual(result[67]['delivery_quantity'], 37)

        statement_text = str(db.execute.await_args_list[1].args[0])
        self.assertIn('purchase_supplier_delivery_detail.purchase_order_id', statement_text)

    async def test_create_purchase_orders_from_workbench_groups_can_defer_commit_to_outer_transaction(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = {
            'supplier_id': 99,
            'supplier_name': 'B',
            'mold_id': 33,
            'mold_no': 'M-33',
            'receive_mode': 'company_warehouse',
            'request_ids': [18],
            'request_nos': ['PR-18'],
            'request_expected_dates': [],
            'detail_count': 1,
            'total_quantity': 3,
            'total_amount': 30,
            'details': [
                {
                    'request_detail_id': 5001,
                    'mold_id': 33,
                    'mold_no': 'M-33',
                    'remaining_quantity': 3,
                    'unit_price': 10,
                    'total_price': 30,
                }
            ],
        }

        with patch(
            'module_admin.service.purchase_order_service.PurchaseOrderService._create_purchase_order_core',
            AsyncMock(return_value=SimpleNamespace(id=500, order_no='PO-500')),
        ) as create_order_core, patch(
            'module_admin.service.purchase_order_service.PurchaseRequestService.sync_status_by_detail_services',
            AsyncMock(),
        ), patch(
            'module_admin.service.purchase_order_service.PurchaseRequestService.refresh_purchase_request_flow_fields',
            AsyncMock(),
        ):
            result = await PurchaseOrderService.create_purchase_orders_from_workbench_groups_services(
                db,
                [group],
                operator_id=7,
                operator_name='tester',
                commit=False,
            )

        self.assertEqual(result.order_count, 1)
        purchase_order = create_order_core.await_args.args[1]
        self.assertEqual(purchase_order.detail_list[0].mold_id, 33)
        self.assertEqual(purchase_order.detail_list[0].mold_no, 'M-33')
        db.commit.assert_not_awaited()
        db.rollback.assert_not_awaited()

    async def test_prepare_order_details_excludes_source_order_quantity(self):
        purchase_order = PurchaseOrderModel(
            request_id=70,
            partner_id=920208,
            partner_name='青岛科宝新材料科技有限公司',
            detail_list=[PurchaseOrderDetailModel(request_detail_id=846, quantity=4, unit_price=5.9, total_price=119.24)],
        )
        purchase_order.exclude_order_ids = [55]

        request_detail = SimpleNamespace(
            id=846,
            request_id=70,
            supplier_confirmed_flag=1,
            supplier_id=920208,
            supplier_name='青岛科宝新材料科技有限公司',
            bom_id=None,
            material_id=None,
            material_no='UB-01',
            material_mark=None,
            material_name='上垫板',
            specification='',
            unit='件',
            mold_id=None,
            mold_no=None,
            part_id=None,
            part_name=None,
            quantity=4,
        )
        purchase_request = SimpleNamespace(id=70, request_no='PR20260515082106', status=1)
        db = SimpleNamespace(scalar=AsyncMock(return_value=0))

        with (
            patch('module_admin.service.purchase_order_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_id', AsyncMock(return_value=request_detail)),
            patch('module_admin.service.purchase_order_service.PurchaseRequestDao.get_purchase_request_by_id', AsyncMock(return_value=purchase_request)),
        ):
            request_detail_ids, _ = await PurchaseOrderService._prepare_order_details(db, purchase_order)

        self.assertEqual(request_detail_ids, {846})
        self.assertEqual(db.scalar.await_count, 1)


if __name__ == '__main__':
    unittest.main()
