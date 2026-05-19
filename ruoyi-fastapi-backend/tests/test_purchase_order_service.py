import sys
import types
import unittest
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

from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel
from module_admin.service.purchase_order_service import PurchaseOrderService


class PurchaseOrderServiceTestCase(unittest.TestCase):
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


class PurchaseOrderServiceAsyncTestCase(unittest.IsolatedAsyncioTestCase):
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
