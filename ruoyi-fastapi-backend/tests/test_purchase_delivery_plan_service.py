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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
from module_admin.entity.vo.purchase_delivery_plan_vo import (
    OutsourceDeliveryReceiptModel,
    PurchaseDeliveryPlanSplitItemModel,
    PurchaseDeliveryPlanSplitModel,
)


class PurchaseDeliveryPlanServiceRuleTestCase(unittest.TestCase):
    def test_validate_split_quantities_rejects_over_order_quantity(self):
        with self.assertRaisesRegex(ValueError, '送货计划数量合计不能超过采购订单明细数量'):
            PurchaseDeliveryPlanService.validate_split_quantities(
                order_quantity=Decimal('10'),
                existing_active_quantity=Decimal('3'),
                new_plan_quantities=[Decimal('8')],
            )

    def test_validate_split_quantities_accepts_exact_total(self):
        PurchaseDeliveryPlanService.validate_split_quantities(
            order_quantity=Decimal('10'),
            existing_active_quantity=Decimal('3'),
            new_plan_quantities=[Decimal('7')],
        )

    def test_calc_amounts_returns_purchase_outsource_and_diff(self):
        result = PurchaseDeliveryPlanService.calc_company_confirm_amounts(
            quantity=Decimal('7'),
            purchase_in_price=Decimal('12.50'),
            outsource_out_price=Decimal('13.20'),
        )

        self.assertEqual(result['purchase_in_amount'], Decimal('87.50'))
        self.assertEqual(result['outsource_out_amount'], Decimal('92.40'))
        self.assertEqual(result['price_diff_amount'], Decimal('4.90'))

    def test_execution_logic_is_owned_by_execution_service(self):
        delivery_plan_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_service.py'
        ).read_text(encoding='utf-8')
        execution_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_execution_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDeliveryPlanExecutionService.processor_receipt_services',
            'PurchaseDeliveryPlanExecutionService.supplier_ship_plan_services',
        ]:
            self.assertIn(marker, delivery_plan_service)

        for marker in [
            'class PurchaseDeliveryPlanExecutionService:',
            'async def processor_receipt_services',
            'async def supplier_ship_plan_services',
            'OutsourceDeliveryReceipt(',
            "'只有待发货送货计划允许供应商发货'",
        ]:
            self.assertIn(marker, execution_service)

        for marker in [
            'OutsourceDeliveryReceipt(',
            "'只有待发货送货计划允许供应商发货'",
        ]:
            self.assertNotIn(marker, delivery_plan_service)
            self.assertIn(marker, execution_service)

    def test_split_logic_is_owned_by_split_service(self):
        delivery_plan_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_service.py'
        ).read_text(encoding='utf-8')
        split_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_delivery_plan_split_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'PurchaseDeliveryPlanSplitService.validate_split_quantities',
            'PurchaseDeliveryPlanSplitService.generate_plan_no',
            'PurchaseDeliveryPlanSplitService.split_order_detail_services',
        ]:
            self.assertIn(marker, delivery_plan_service)

        for marker in [
            'class PurchaseDeliveryPlanSplitService:',
            'async def split_order_detail_services',
            'PurchaseDeliveryPlan(',
            "'送货计划数量合计不能超过采购订单明细数量'",
        ]:
            self.assertIn(marker, split_service)

        for marker in [
            'PurchaseDeliveryPlan(',
            'PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
        ]:
            self.assertNotIn(marker, delivery_plan_service)
            self.assertIn(marker, split_service)


class PurchaseDeliveryPlanServiceAsyncTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_split_order_detail_creates_two_plans_with_snapshots(self):
        order_detail = SimpleNamespace(
            id=101,
            order_id=55,
            order_no='PO-55',
            material_id=8,
            material_no='MAT-8',
            material_name='物料A',
            specification='10*20',
            unit='件',
            quantity=Decimal('10'),
            mold_id=1,
            mold_no='M-01',
            part_id=2,
            part_no='P-02',
            part_name='零件2',
        )
        purchase_order = {'id': 55, 'order_no': 'PO-55', 'partner_id': 88, 'partner_name': '供应商A'}
        payload = PurchaseDeliveryPlanSplitModel(
            purchase_order_detail_id=101,
            plans=[
                PurchaseDeliveryPlanSplitItemModel(
                    planned_quantity=Decimal('3'),
                    receive_mode='company_warehouse',
                    receive_site_id=1,
                    receive_site_name='本厂仓库',
                    receive_site_type='company',
                    address_snapshot='青岛本厂',
                ),
                PurchaseDeliveryPlanSplitItemModel(
                    planned_quantity=Decimal('7'),
                    receive_mode='direct_to_outsource',
                    receiver_partner_id=99,
                    receiver_partner_name='委外商A',
                    receive_site_type='outsource',
                    address_snapshot='委外地址',
                ),
            ],
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_split_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id',
                AsyncMock(return_value=order_detail),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_split_service.PurchaseOrderDao.get_purchase_order_by_id',
                AsyncMock(return_value=purchase_order),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_split_service.PurchaseDeliveryPlanDao.get_active_quantity_by_order_detail_id',
                AsyncMock(return_value=Decimal('0')),
            ),
            patch('module_admin.service.purchase_delivery_plan_split_service.PurchaseDeliveryPlanDao.add_plan', AsyncMock()) as add_plan,
        ):
            await PurchaseDeliveryPlanService.split_order_detail_services(
                db=SimpleNamespace(commit=AsyncMock()),
                payload=payload,
                operator_id=7,
            )

        self.assertEqual(add_plan.await_count, 2)
        first_plan = add_plan.await_args_list[0].args[1]
        second_plan = add_plan.await_args_list[1].args[1]
        self.assertEqual(first_plan.receive_mode, 'company_warehouse')
        self.assertEqual(first_plan.planned_quantity, Decimal('3'))
        self.assertEqual(second_plan.receive_mode, 'direct_to_outsource')
        self.assertEqual(second_plan.receiver_partner_id, 99)
        self.assertEqual(second_plan.address_snapshot, '委外地址')

    async def test_supplier_ship_plan_updates_quantity_and_status(self):
        plan = SimpleNamespace(
            id=12,
            supplier_id=88,
            planned_quantity=Decimal('7'),
            shipped_quantity=Decimal('0'),
            status='pending_ship',
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_execution_service.PurchaseDeliveryPlanDao.get_by_id',
                AsyncMock(return_value=plan),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_execution_service.PurchaseDeliveryPlanDao.edit_plan',
                AsyncMock(),
            ) as edit_plan,
        ):
            await PurchaseDeliveryPlanService.supplier_ship_plan_services(
                db=SimpleNamespace(commit=AsyncMock()),
                plan_id=12,
                supplier_id=88,
                shipped_quantity=Decimal('7'),
                operator_id=9,
                logistics_no='SF001',
                remark='发往委外商',
            )

        payload = edit_plan.await_args.args[1]
        self.assertEqual(payload['id'], 12)
        self.assertEqual(payload['shipped_quantity'], Decimal('7'))
        self.assertEqual(payload['status'], 'supplier_shipped')

    async def test_processor_receipt_records_receipt_and_moves_to_company_confirm(self):
        plan = SimpleNamespace(
            id=12,
            purchase_order_id=20,
            purchase_order_detail_id=30,
            supplier_id=88,
            supplier_name='供应商A',
            receiver_partner_id=99,
            receiver_partner_name='委外商A',
            shipped_quantity=Decimal('7'),
            receive_mode='direct_to_outsource',
            status='supplier_shipped',
        )
        payload = OutsourceDeliveryReceiptModel(
            delivery_plan_id=12,
            received_quantity=Decimal('6'),
            qualified_quantity=Decimal('6'),
            exception_quantity=Decimal('0'),
            receipt_voucher='RV-1',
            remark='委外已收',
        )
        db = SimpleNamespace(commit=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_execution_service.PurchaseDeliveryPlanDao.get_by_id',
                AsyncMock(return_value=plan),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_execution_service.OutsourceDeliveryReceiptDao.add',
                AsyncMock(),
            ) as add_receipt,
            patch(
                'module_admin.service.purchase_delivery_plan_execution_service.PurchaseDeliveryPlanDao.edit_plan',
                AsyncMock(),
            ) as edit_plan,
        ):
            await PurchaseDeliveryPlanService.processor_receipt_services(
                db=db,
                payload=payload,
                operator_id=9,
                operator_name='tester',
            )

        receipt = add_receipt.await_args.args[1]
        self.assertEqual(receipt.delivery_plan_id, 12)
        self.assertEqual(receipt.received_quantity, Decimal('6'))
        self.assertEqual(receipt.receipt_status, 'processor_received')
        plan_payload = edit_plan.await_args.args[1]
        self.assertEqual(plan_payload['id'], 12)
        self.assertEqual(plan_payload['received_quantity'], Decimal('6'))
        self.assertEqual(plan_payload['status'], 'company_pending_confirm')
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
