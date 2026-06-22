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

from module_admin.entity.vo.purchase_delivery_plan_vo import OutsourceDeliveryCompanyConfirmModel
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService


class PurchaseDeliveryPlanVirtualFlowTestCase(unittest.IsolatedAsyncioTestCase):
    def test_delivery_plan_facade_delegates_company_confirm_flow(self):
        source = (BACKEND_ROOT / 'module_admin/service/purchase_delivery_plan_service.py').read_text(
            encoding='utf-8'
        )

        self.assertIn('PurchaseDeliveryPlanCompanyConfirmService.company_confirm_services', source)
        self.assertNotIn('OutsourceDeliveryCompanyConfirm(', source)
        self.assertNotIn('PurchaseVirtualStockFlow(', source)

    async def test_company_confirm_creates_virtual_inbound_and_outbound_flows(self):
        plan = SimpleNamespace(
            id=10,
            purchase_order_id=20,
            purchase_order_detail_id=30,
            supplier_id=40,
            supplier_name='供应商',
            receiver_partner_id=50,
            receiver_partner_name='委外商',
            material_id=60,
            material_no='MAT-60',
            material_name='物料',
            specification='规格',
            unit='件',
            receive_mode='direct_to_outsource',
            status='company_pending_confirm',
        )
        receipt = SimpleNamespace(id=70, delivery_plan_id=10, received_quantity=Decimal('7'))
        payload = OutsourceDeliveryCompanyConfirmModel(
            delivery_plan_id=10,
            receipt_id=70,
            confirmed_quantity=Decimal('7'),
            qualified_quantity=Decimal('7'),
            purchase_in_price=Decimal('12.50'),
            outsource_out_price=Decimal('13.20'),
            price_diff_reason='核算价差',
            create_virtual_flows=True,
        )

        with (
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.PurchaseDeliveryPlanDao.get_by_id',
                AsyncMock(return_value=plan),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.OutsourceDeliveryReceiptDao.get_by_id',
                AsyncMock(return_value=receipt),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.OutsourceDeliveryCompanyConfirmDao.add',
                AsyncMock(side_effect=lambda db, confirm: setattr(confirm, 'id', 80) or confirm),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.OutsourceDeliveryCompanyConfirmDao.get_by_plan_receipt',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.PurchaseVirtualStockFlowDao.get_by_company_confirm_and_type',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.PurchaseVirtualStockFlowDao.add',
                AsyncMock(
                    side_effect=lambda db, flow: setattr(
                        flow, 'id', 90 if flow.flow_type == 'virtual_purchase_inbound' else 91
                    )
                    or flow
                ),
            ) as add_flow,
            patch(
                'module_admin.service.purchase_delivery_plan_company_confirm_service.PurchaseDeliveryPlanDao.edit_plan',
                AsyncMock(),
            ) as edit_plan,
        ):
            await PurchaseDeliveryPlanService.company_confirm_services(
                db=SimpleNamespace(commit=AsyncMock()),
                payload=payload,
                operator_id=1,
                operator_name='admin',
            )

        self.assertEqual(add_flow.await_count, 2)
        inbound_flow = add_flow.await_args_list[0].args[1]
        outbound_flow = add_flow.await_args_list[1].args[1]
        self.assertEqual(inbound_flow.flow_type, 'virtual_purchase_inbound')
        self.assertEqual(inbound_flow.amount, Decimal('87.50'))
        self.assertEqual(outbound_flow.flow_type, 'virtual_outsource_outbound')
        self.assertEqual(outbound_flow.amount, Decimal('92.40'))
        edit_plan.assert_awaited()


if __name__ == '__main__':
    unittest.main()
